"""Executa a skill de cronologia sobre um documento paginado.
recebe um documento já organizado por página, carrega a skill e devolve a cronologia estruturada.
"""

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
    """Lê as instruções da skill de cronologia."""
    return ARQUIVO_SKILL.read_text(encoding="utf-8")


def gerar_cronologia(documento: Documento) -> Cronologia:
    """Envia o documento ao modelo e devolve uma cronologia estruturada."""
    modelo = criar_modelo()
    modelo_estruturado = modelo.with_structured_output(
        schema=Cronologia.model_json_schema(),
        method="json_schema",
    )

    mensagens = [
        ("system", carregar_skill()),
        (
            "human",
            "Monte a cronologia com base neste documento:\n\n"
            + documento.model_dump_json(),
        ),
    ]

    resposta = modelo_estruturado.invoke(mensagens)
    return Cronologia.model_validate(resposta)