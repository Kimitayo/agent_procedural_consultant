"""Interface do ROBIN. Recebe chunks, executa o grafo e apresenta o parecer."""

# python -m streamlit run .\interface\app.py

import hashlib
import json
import logging
import os
import sys
from pathlib import Path
from typing import Annotated

import streamlit as st
from pydantic import BaseModel, Field, StringConstraints, TypeAdapter, ValidationError


# O Streamlit executa este arquivo a partir da pasta interface.
RAIZ_PROJETO = Path(__file__).resolve().parents[1]
if str(RAIZ_PROJETO) not in sys.path:
    sys.path.insert(0, str(RAIZ_PROJETO))

from agente.graph import Estado, grafo
from agente.modelo import obter_nome_modelo


class Chunk(BaseModel):
    conteudo_extraido_id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    pagina: int = Field(ge=1, strict=True)
    chunk_sequencia_na_pagina: int = Field(ge=0, strict=True)
    texto_md: str = Field(min_length=1)


LISTA_CHUNKS = TypeAdapter(list[Chunk])
LOGGER = logging.getLogger(__name__)


def ler_chunks(arquivo: bytes) -> list[dict]:
    """Lê o mesmo formato de entrada aceito pelo comando do terminal."""
    try:
        texto = arquivo.decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        raise ValueError("Salve o JSON com codificação UTF-8 e envie novamente.") from erro

    try:
        chunks = LISTA_CHUNKS.validate_json(texto)
    except ValidationError as erro:
        falha = erro.errors(include_input=False, include_url=False)[0]
        if falha["type"] == "json_invalid":
            raise ValueError("O arquivo contém JSON inválido.") from erro
        if not falha["loc"]:
            raise ValueError("O JSON deve conter uma lista de chunks.") from erro
        indice, *campo = falha["loc"]
        detalhe = f" Confira o campo `{'.'.join(map(str, campo))}`." if campo else ""
        raise ValueError(f"O chunk {indice + 1} é inválido.{detalhe}") from erro

    if not chunks:
        raise ValueError("O arquivo precisa conter pelo menos um chunk.")
    if len({chunk.conteudo_extraido_id for chunk in chunks}) != 1:
        raise ValueError("Envie os chunks de um único documento por vez.")

    return [chunk.model_dump() for chunk in chunks]


def mostrar_resultado(resultado: Estado) -> None:
    """Mostra o documento gerado e o parecer registrado em cada tentativa."""
    cronologia = resultado["cronologia"]
    aprovado = resultado["parecer"]["aprovado"]
    status = "REVISAO_HUMANA" if aprovado else "REPROVADA"

    if aprovado:
        st.success("Validação automática aprovada. Aguardando revisão humana.")
    else:
        st.error("A cronologia atingiu o limite de tentativas sem aprovação.")

    paginas, eventos, tentativas = st.columns(3)
    paginas.metric("Páginas lidas", len(resultado["documento"].paginas))
    eventos.metric("Eventos", len(cronologia.eventos) if cronologia else 0)
    tentativas.metric("Tentativas", resultado["tentativas"])

    coluna_cronologia, coluna_avaliacao = st.columns([3, 2], gap="large")

    with coluna_cronologia:
        st.subheader("Cronologia processual")
        if cronologia is None:
            st.info("O agente não produziu uma cronologia válida.")
        else:
            if not cronologia.eventos:
                st.info("Nenhum evento verificável foi encontrado.")
            for evento in cronologia.eventos:
                with st.container(border=True):
                    st.markdown(f"**{evento.data:%d-%m-%Y}**")
                    st.text(evento.fato, width="stretch")
                    with st.expander(f"Evidência na página {evento.pagina}"):
                        st.text(evento.trecho_evidencia, width="stretch")

            if cronologia.pendencias:
                st.subheader("Pendências")
                for pendencia in cronologia.pendencias:
                    with st.container(border=True):
                        st.text(pendencia, width="stretch")

    with coluna_avaliacao:
        st.subheader("Histórico das rubricas")
        for numero, parecer in enumerate(resultado["historico"], 1):
            rotulo = "Aprovada" if parecer["aprovado"] else "Reprovada"
            with st.expander(f"Tentativa {numero} · {rotulo}", expanded=True):
                if parecer["aprovado"]:
                    st.caption("Nenhum problema apontado pelo validador.")
                for problema in parecer["problemas"]:
                    st.text(problema, width="stretch")

        saida = {
            "cronologia": cronologia.model_dump(mode="json") if cronologia else None,
            "status": status,
            "tentativas": resultado["tentativas"],
            "parecer": resultado["parecer"],
            "historico": resultado["historico"],
        }
        st.download_button(
            "Baixar resultado em JSON",
            data=json.dumps(saida, ensure_ascii=False, indent=2),
            file_name="cronologia-robin.json",
            mime="application/json",
            on_click="ignore",
            width="stretch",
        )


def main() -> None:
    st.set_page_config(page_title="Consultor Processual", layout="wide")
    st.title("Consultor Processual")
    st.write("Gere uma cronologia com evidências e acompanhe o parecer de cada tentativa.")

    with st.container(border=True):
        arquivo = st.file_uploader("Envie o JSON com os chunks", type=["json"])
        analisar = st.button("Gerar cronologia", type="primary", disabled=arquivo is None)

    if arquivo is None:
        st.session_state.pop("execucao_robin", None)
        return

    dados = arquivo.getvalue()
    chave = hashlib.sha256(dados).hexdigest()
    execucao = st.session_state.get("execucao_robin")
    if execucao is not None and execucao["chave"] != chave:
        st.session_state.pop("execucao_robin")
        execucao = None

    if analisar:
        st.session_state.pop("execucao_robin", None)
        try:
            chunks = ler_chunks(dados)
            nome_modelo = obter_nome_modelo()
        except ValueError as erro:
            st.error(str(erro))
            return

        if nome_modelo.startswith("google_genai:") and not (
            os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
        ):
            st.error("Configure GOOGLE_API_KEY ou GEMINI_API_KEY no arquivo .env.")
            return

        try:
            with st.spinner("Montando a cronologia e avaliando as rubricas…", show_time=True):
                resultado = grafo.invoke({"chunks": chunks})
        except Exception as erro:
            LOGGER.error("Falha ao executar o grafo (%s).", type(erro).__name__)
            st.error("A execução falhou. Confira a configuração do modelo e tente novamente.")
            return

        execucao = {"chave": chave, "resultado": resultado}
        st.session_state["execucao_robin"] = execucao

    if execucao is not None:
        mostrar_resultado(execucao["resultado"])


if __name__ == "__main__":
    main()
