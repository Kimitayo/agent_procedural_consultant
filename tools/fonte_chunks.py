"""Converte os chunks de uma extração em um documento paginado."""

from collections import defaultdict

from agente.schemas import Documento, Pagina


def montar_documento(chunks: list[dict]) -> Documento:
    if not chunks:
        raise ValueError("A extração precisa conter pelo menos um chunk.")

    ids = {chunk["conteudo_extraido_id"] for chunk in chunks}
    if len(ids) != 1:
        raise ValueError("Envie os chunks de um único documento por vez.")

    partes_por_pagina: dict[int, list[str]] = defaultdict(list)

    chunks_ordenados = sorted(
        chunks,
        key=lambda chunk: (chunk["pagina"], chunk["chunk_sequencia_na_pagina"]),
    )

    for chunk in chunks_ordenados:
        partes_por_pagina[chunk["pagina"]].append(chunk["texto_md"])

    return Documento(
        documento_id=next(iter(ids)),
        paginas=[
            Pagina(numero=numero, texto="\n\n".join(partes))
            for numero, partes in partes_por_pagina.items()
        ],
    )