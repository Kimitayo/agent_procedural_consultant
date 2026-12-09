"""Executa o grafo com um arquivo JSON de chunks e exibe o parecer."""

import argparse
import json
from pathlib import Path

from agente.graph import grafo


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("arquivo", type=Path, help="JSON com a lista de chunks")
    args = parser.parse_args()

    with args.arquivo.open(encoding="utf-8-sig") as arquivo:
        chunks = json.load(arquivo)
    if not isinstance(chunks, list):
        parser.error("O arquivo deve conter uma lista de chunks.")

    resultado = grafo.invoke({"chunks": chunks})
    cronologia = resultado["cronologia"]
    saida = {
        "cronologia": cronologia.model_dump(mode="json") if cronologia is not None else None,
        "status": "REVISAO_HUMANA" if resultado["parecer"]["aprovado"] else "REPROVADA",
        "tentativas": resultado["tentativas"],
        "parecer": resultado["parecer"],
        "historico": resultado["historico"],
    }
    print(json.dumps(saida, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
