"""Orquestra a ferramenta de chunks, a skill e a ferramenta de validação."""

from typing import Literal, NotRequired, TypedDict

from langchain_core.exceptions import OutputParserException
from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agente.executor import gerar_cronologia
from agente.schemas import Cronologia, Documento
from tools.fonte_chunks import montar_documento
from tools.validador import Parecer, validar_cronologia


MAX_TENTATIVAS = 2


class Estado(TypedDict):
    chunks: list[dict]
    documento: NotRequired[Documento]
    cronologia: NotRequired[Cronologia | None]
    erro_saida: NotRequired[str | None]
    parecer: NotRequired[Parecer]
    historico: NotRequired[list[Parecer]]
    tentativas: NotRequired[int]


def juntar_chunks(estado: Estado) -> dict:
    return {
        "documento": montar_documento(estado["chunks"]),
        "tentativas": 0,
        "historico": [],
    }


def executar_skill(estado: Estado) -> dict:
    tentativa = estado["tentativas"] + 1
    parecer = estado.get("parecer")

    try:
        cronologia = gerar_cronologia(
            estado["documento"],
            problemas=parecer["problemas"] if parecer is not None else None,
            cronologia_anterior=estado.get("cronologia"),
        )
    except ValidationError as erro:
        campos = [
            ".".join(map(str, item["loc"])) or "resposta"
            for item in erro.errors(include_input=False)
        ]
        erro_saida = "Corrija a estrutura destes campos: " + ", ".join(campos)
        return {"tentativas": tentativa, "cronologia": None, "erro_saida": erro_saida}
    except OutputParserException:
        return {
            "tentativas": tentativa,
            "cronologia": None,
            "erro_saida": "Devolva a cronologia no formato JSON do schema.",
        }

    return {"tentativas": tentativa, "cronologia": cronologia, "erro_saida": None}


def validar(estado: Estado) -> dict:
    cronologia = estado["cronologia"]
    if cronologia is None:
        parecer: Parecer = {
            "aprovado": False,
            "problemas": [estado["erro_saida"] or "A estrutura da saída é inválida."],
        }
    else:
        parecer = validar_cronologia(estado["documento"], cronologia)

    return {"parecer": parecer, "historico": [*estado["historico"], parecer]}


def decidir_proximo_passo(estado: Estado) -> Literal["revisar", "encerrar"]:
    if not estado["parecer"]["aprovado"] and estado["tentativas"] < MAX_TENTATIVAS:
        return "revisar"
    return "encerrar"


fluxo = StateGraph(Estado)
fluxo.add_node("juntar_chunks", juntar_chunks)
fluxo.add_node("executar_skill", executar_skill)
fluxo.add_node("validar", validar)

fluxo.add_edge(START, "juntar_chunks")
fluxo.add_edge("juntar_chunks", "executar_skill")
fluxo.add_edge("executar_skill", "validar")
fluxo.add_conditional_edges(
    "validar",
    decidir_proximo_passo,
    {"revisar": "executar_skill", "encerrar": END},
)

grafo = fluxo.compile()
