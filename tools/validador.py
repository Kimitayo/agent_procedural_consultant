"""Valida referências e aplica a rubrica em uma chamada separada ao modelo."""

import json
from pathlib import Path
from typing import Literal, TypedDict

from pydantic import BaseModel

from agente.modelo import criar_modelo
from agente.schemas import Cronologia, Documento


ARQUIVO_RUBRICA = Path(__file__).resolve().parents[1] / "rubricas" / "cronologia.md"


class Parecer(TypedDict):
    aprovado: bool
    problemas: list[str]


class Falha(BaseModel):
    criterio: Literal[
        "seguimento_de_instrucoes",
        "concisao",
        "completude",
        "fidelidade_a_fonte",
        "precisao_da_referencia",
        "privacidade",
    ]
    correcao: str


class Avaliacao(BaseModel):
    falhas: list[Falha]


def verificar_referencias(documento: Documento, cronologia: Cronologia) -> list[str]:
    problemas = []
    paginas = {pagina.numero: pagina.texto for pagina in documento.paginas}
    datas = [evento.data for evento in cronologia.eventos]

    if datas != sorted(datas):
        problemas.append("Ordene os acontecimentos do mais antigo para o mais recente.")

    for numero, evento in enumerate(cronologia.eventos, start=1):
        if evento.documento != documento.documento_id:
            problemas.append(f"Evento {numero}: corrija o identificador do documento.")
        elif evento.pagina not in paginas:
            problemas.append(f"Evento {numero}: a página {evento.pagina} não consta na entrada.")
        else:
            trecho = " ".join(evento.trecho_evidencia.split())
            texto_pagina = " ".join(paginas[evento.pagina].split())
            if not trecho or trecho not in texto_pagina:
                problemas.append(f"Evento {numero}: cite um trecho presente na página indicada.")

    return problemas


def aplicar_rubrica(documento: Documento, cronologia: Cronologia) -> list[str]:
    modelo = criar_modelo().with_structured_output(
        schema=Avaliacao.model_json_schema(),
        method="json_schema",
    )
    dados = {
        "documento": documento.model_dump(mode="json"),
        "cronologia": cronologia.model_dump(mode="json"),
    }
    resposta = modelo.invoke([
        ("system", ARQUIVO_RUBRICA.read_text(encoding="utf-8")),
        ("human", json.dumps(dados, ensure_ascii=False)),
    ])
    avaliacao = Avaliacao.model_validate(resposta)
    return [f"{falha.criterio}: {falha.correcao}" for falha in avaliacao.falhas]


def validar_cronologia(documento: Documento, cronologia: Cronologia) -> Parecer:
    """Executa as verificações locais antes das verificações semânticas."""
    problemas = verificar_referencias(documento, cronologia)
    if not problemas:
        problemas = aplicar_rubrica(documento, cronologia)
    return {"aprovado": not problemas, "problemas": problemas}
