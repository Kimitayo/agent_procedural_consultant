"""Define o documento de entrada e a cronologia de saída do agente."""

import re
from datetime import date, datetime

from pydantic import BaseModel, Field, field_serializer, field_validator


class Pagina(BaseModel):
    numero: int = Field(ge=1, strict=True)
    texto: str


class Documento(BaseModel):
    documento_id: str
    paginas: list[Pagina] = Field(min_length=1)


class Evento(BaseModel):
    data: date = Field(description="Data no formato DD-MM-AAAA")
    fato: str
    documento: str
    pagina: int = Field(ge=1, strict=True)
    trecho_evidencia: str

    @field_validator("data", mode="before", json_schema_input_type=str)
    @classmethod
    def ler_data(cls, valor: object) -> object:
        """Converte a data recebida como texto para uma data do Python."""
        if isinstance(valor, str) and re.fullmatch(r"[0-9]{2}-[0-9]{2}-[0-9]{4}", valor):
            return datetime.strptime(valor, "%d-%m-%Y").date()
        return valor

    @field_serializer("data", when_used="json")
    def exibir_data(self, valor: date) -> str:
        """Escreve a data em dia, mês e ano no JSON."""
        return f"{valor.day:02d}-{valor.month:02d}-{valor.year:04d}"


class Cronologia(BaseModel):
    eventos: list[Evento]
    pendencias: list[str]