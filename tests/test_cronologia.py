"""Testa o fluxo com respostas controladas, sem chamar o Gemini."""

import unittest
from unittest.mock import Mock, patch

from agente.graph import grafo
from agente.schemas import Cronologia
from tools.fonte_chunks import montar_documento


TRECHO = "Em 3 de dezembro de 2026, foi realizado o atendimento."
CHUNKS = [{
    "conteudo_extraido_id": "teste",
    "pagina": 1,
    "chunk_sequencia_na_pagina": 1,
    "texto_md": TRECHO,
}]
EVENTO = {
    "data": "2026-12-03",
    "fato": "Foi realizado o atendimento.",
    "documento": "teste",
    "pagina": 1,
    "trecho_evidencia": TRECHO,
}
CORRETA = {"eventos": [EVENTO], "pendencias": []}


class TesteCronologia(unittest.TestCase):
    def executar(self, respostas, avaliacoes):
        gerador = Mock()
        gerador.with_structured_output.return_value.invoke.side_effect = respostas
        avaliador = Mock()
        avaliador.with_structured_output.return_value.invoke.side_effect = avaliacoes

        with (
            patch("agente.executor.criar_modelo", return_value=gerador),
            patch("tools.validador.criar_modelo", return_value=avaliador),
            patch("agente.graph.montar_documento", wraps=montar_documento) as juntar,
        ):
            resultado = grafo.invoke({"chunks": CHUNKS})
            self.assertEqual(juntar.call_count, 1)

        chamadas = gerador.with_structured_output.return_value.invoke.call_args_list
        return resultado, [chamada.args[0][1][1] for chamada in chamadas]

    def test_cinco_casos_do_seminario(self):
        sem_pagina = {chave: valor for chave, valor in EVENTO.items() if chave != "pagina"}
        casos = [
            ("correta", CORRETA, None, None),
            ("fato inventado", {"eventos": [dict(EVENTO, fato="Houve perícia.")], "pendencias": []},
             {"criterio": "fidelidade_a_fonte", "correcao": "Remova a perícia."}, "Remova"),
            ("omissão", {"eventos": [], "pendencias": []},
             {"criterio": "completude", "correcao": "Inclua o atendimento da página 1."}, "Inclua"),
            ("página inexistente", {"eventos": [dict(EVENTO, pagina=8)], "pendencias": []},
             None, "página 8"),
            ("campo ausente", {"eventos": [sem_pagina], "pendencias": []},
             None, "eventos.0.pagina"),
        ]

        for nome, resposta, falha, feedback in casos:
            with self.subTest(caso=nome):
                respostas = [resposta, CORRETA] if feedback else [CORRETA]
                avaliacoes = [{"falhas": [falha]}] if falha else []
                resultado, mensagens = self.executar(respostas, avaliacoes + [{"falhas": []}])
                self.assertTrue(resultado["parecer"]["aprovado"])
                self.assertIsInstance(resultado["cronologia"], Cronologia)
                self.assertEqual(resultado["tentativas"], 2 if feedback else 1)
                if feedback:
                    self.assertFalse(resultado["historico"][0]["aprovado"])
                    self.assertIn(feedback, mensagens[1])
                if falha:
                    self.assertIn("cronologia_anterior", mensagens[1])

    def test_encerra_quando_a_correcao_tambem_reprova(self):
        pagina_invalida = {"eventos": [dict(EVENTO, pagina=8)], "pendencias": []}
        resultado, mensagens = self.executar([pagina_invalida, pagina_invalida], [])
        self.assertFalse(resultado["parecer"]["aprovado"])
        self.assertEqual(resultado["tentativas"], 2)
        self.assertEqual(len(mensagens), 2)
