"""
Configuração do modelo de linguagem.

Carrega o .env da raiz do projeto, escolhe o modelo,
verifica a chave do Gemini e inicializa o cliente LangChain.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
MODELO_PADRAO = "gemini-3.1-flash-lite"

load_dotenv(RAIZ_PROJETO / ".env")


def obter_nome_modelo() -> str:
    """Resolve o nome do modelo e adiciona o provedor quando necessário."""
    nome = (
        os.getenv("CHAT_MODEL")
        or os.getenv("GEMINI_MODEL")
        or MODELO_PADRAO
    ).strip()

    if not nome:
        raise ValueError("O nome do modelo não pode estar vazio.")

    if ":" not in nome:
        nome = f"google_genai:{nome}"

    return nome


def criar_modelo():
    """Inicializa o modelo com as credenciais e os parâmetros do ambiente."""
    nome = obter_nome_modelo()

    if nome.startswith("google_genai:"):
        if not (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")):
            raise RuntimeError(
                "Configure GOOGLE_API_KEY ou GEMINI_API_KEY no arquivo .env."
            )

    parametros = {}
    temperatura = os.getenv("CHAT_TEMPERATURE", "").strip() 

    if temperatura: 
        try:
            parametros["temperature"] = float(temperatura)
        except ValueError as erro:
            raise ValueError(
                "CHAT_TEMPERATURE precisa ser um número, como 0.2."
            ) from erro

    return init_chat_model(nome, **parametros)