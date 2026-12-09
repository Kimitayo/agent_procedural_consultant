"""Aplica a skill de cronologia e recupera o identificador a partir da entrada."""

import json
from pathlib import Path

from agente.modelo import criar_modelo
from agente.schemas import Cronologia, Documento


ARQUIVO_SKILL = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "cronologia-processual"
    / "SKILL.md"
)


def carregar_skill() -> str:
    return ARQUIVO_SKILL.read_text(encoding="utf-8")

def corrigir_paginas_por_evidencia(documento: Documento, cronologia: Cronologia) -> None:
    """Corrige referências quando a citação aparece em uma única página."""
    textos_por_pagina = {
        pagina.numero: " ".join(pagina.texto.split())
        for pagina in documento.paginas
    }

    for evento in cronologia.eventos:
        trecho = " ".join(evento.trecho_evidencia.split())
        if evento.pagina not in textos_por_pagina or not trecho:
            continue
        if trecho in textos_por_pagina[evento.pagina]:
            continue

        paginas_encontradas = [
            numero
            for numero, texto in textos_por_pagina.items()
            if trecho in texto
        ]
        if len(paginas_encontradas) == 1:
            evento.pagina = paginas_encontradas[0]


def gerar_cronologia(
    documento: Documento,
    problemas: list[str] | None = None,
    cronologia_anterior: Cronologia | None = None,
) -> Cronologia:
    """Gera ou revisa a cronologia e associa cada evento ao documento de origem."""
    entrada = {"documento": documento.model_dump(mode="json")}
    if problemas:
        entrada["parecer"] = problemas
        if cronologia_anterior is not None:
            entrada["cronologia_anterior"] = cronologia_anterior.model_dump(mode="json")

    # O programa já conhece o ID. O modelo só extrai os dados do evento.
    esquema = Cronologia.model_json_schema()
    esquema_evento = esquema["$defs"]["Evento"]
    del esquema_evento["properties"]["documento"]
    esquema_evento["required"].remove("documento")

    modelo = criar_modelo().with_structured_output(
        schema=esquema,
        method="json_schema",
    )
    mensagens = [
        (
            "system",
            carregar_skill()
            + "\n\nNa sua resposta, cada evento contém apenas data, fato, pagina e "
            "trecho_evidencia. O programa preenche o identificador do documento.",
        ),
        (
            "human",
            "Monte a cronologia a partir de documento. Se houver um parecer, "
            "corrija os pontos indicados e devolva a cronologia completa.\n\n"
            + json.dumps(entrada, ensure_ascii=False),
        ),
    ]

    resposta = modelo.invoke(mensagens)
    if isinstance(resposta, dict) and isinstance(resposta.get("eventos"), list):
        eventos = []
        for evento in resposta["eventos"]:
            if isinstance(evento, dict):
                evento = {**evento, "documento": documento.documento_id}
            eventos.append(evento)
        resposta = {**resposta, "eventos": eventos}

    cronologia = Cronologia.model_validate(resposta)
    corrigir_paginas_por_evidencia(documento, cronologia)
    return cronologia