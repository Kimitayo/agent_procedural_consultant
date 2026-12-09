"""Executa a skill de cronologia e usa o parecer nas tentativas de correção."""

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


def gerar_cronologia(
    documento: Documento,
    problemas: list[str] | None = None,
    cronologia_anterior: Cronologia | None = None,
) -> Cronologia:
    """Gera a cronologia, revisando a última versão quando houver um parecer."""
    entrada = {"documento": documento.model_dump(mode="json")}
    if problemas:
        entrada["parecer"] = problemas
        if cronologia_anterior is not None:
            entrada["cronologia_anterior"] = cronologia_anterior.model_dump(mode="json")

    modelo = criar_modelo().with_structured_output(
        schema=Cronologia.model_json_schema(),
        method="json_schema",
    )
    mensagens = [
        ("system", carregar_skill()),
        (
            "human",
            "Monte a cronologia a partir de documento. Se houver um parecer, "
            "corrija os pontos indicados e devolva a cronologia completa.\n\n"
            + json.dumps(entrada, ensure_ascii=False),
        ),
    ]
    return Cronologia.model_validate(modelo.invoke(mensagens))
