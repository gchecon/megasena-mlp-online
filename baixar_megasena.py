#!/usr/bin/env python3
"""Baixa e valida o historico oficial da Mega-Sena (formato XLSX).

Exemplos:
    py -3 baixar_megasena.py
    py -3 baixar_megasena.py --destino "D:\\Projetos\\Pessoais\\megasena-mlp-online\\results\\megasena_resultados.xlsx"

Requer apenas Python 3.10+; nao altera bancos SQLite. A logica de download
fica em megasena/downloader.py (compartilhada com a aba 'Arquivo / Carga').
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from megasena.downloader import ErroDownload, baixar_historico


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destino", type=Path, default=Path("results/megasena_resultados.xlsx"),
        help="Caminho do arquivo XLSX (padrao: results/megasena_resultados.xlsx).",
    )
    parser.add_argument("--timeout", type=float, default=25, help="Segundos por requisicao.")
    parser.add_argument("--tentativas", type=int, default=3, help="Numero de tentativas por requisicao.")
    parser.add_argument(
        "--sem-verificar-atualidade", action="store_true",
        help="Nao consulta a API do ultimo concurso (uso excepcional).",
    )
    args = parser.parse_args()
    if args.timeout <= 0 or args.tentativas < 1:
        parser.error("--timeout deve ser positivo e --tentativas deve ser >= 1")

    try:
        print("Baixando o historico da Mega-Sena diretamente da Caixa...")
        resultado = baixar_historico(
            args.destino, args.timeout, args.tentativas,
            verificar_atualidade=not args.sem_verificar_atualidade,
            log=lambda msg: print(msg, file=sys.stderr),
        )
        if not resultado.alterado:
            print(f"Sem alteracoes: {args.destino} (ate o concurso {resultado.ultimo}).")
            return 0
        print(f"Salvo: {args.destino.resolve()}")
        print(f"Concursos validados: {resultado.total}. Ultimo: {resultado.ultimo}.")
        print(f"SHA-256: {resultado.sha256}")
        return 0
    except (ErroDownload, OSError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
