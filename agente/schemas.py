"""Define o documento que o agente recebe e a cronologia que ele devolve."""

# schemas.py serve para definir os modelos de dados que o agente utiliza para receber informações e retornar resultados. Ele contém definições de classes que representam páginas de documentos, documentos completos, eventos extraídos e a cronologia de eventos.

from datetime import date

from pydantic import BaseModel, Field

#########################
###### ENTRADA ##########

# Entrada do agente
class Pagina(BaseModel):
    numero: int = Field(ge=1, strict=True)
    texto: str

# agrupa o texto por página
class Documento(BaseModel):
    documento_id: str
    paginas: list[Pagina] = Field(min_length=1)


#########################
###### SAÍDA ##########
# Saída do agente
class Evento(BaseModel):
    data: date
    fato: str 
    documento: str 
    pagina: int = Field(ge=1, strict=True) # número da página do documento que evidencia o fato
    trecho_evidencia: str # trecho do documento que evidencia o fato


class Cronologia(BaseModel):
    eventos: list[Evento]
    pendencias: list[str]