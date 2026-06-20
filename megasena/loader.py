"""Carga da planilha de resultados (formato Caixa) para o SQLite (requisito 5)."""
from __future__ import annotations

import pandas as pd

from .database import Concurso, get_existing_concursos, insert_concursos

REQUIRED_COLUMNS = [
    "Concurso",
    "Data do Sorteio",
    "Bola1",
    "Bola2",
    "Bola3",
    "Bola4",
    "Bola5",
    "Bola6",
]


class PlanilhaInvalidaError(Exception):
    pass


def _read_sheet(file_path: str) -> pd.DataFrame:
    df = pd.read_excel(file_path)
    faltando = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if faltando:
        raise PlanilhaInvalidaError(
            "A planilha não possui as colunas esperadas do layout da Caixa: "
            + ", ".join(faltando)
        )
    return df


def load_excel_to_db(file_path: str) -> tuple[int, int]:
    """Lê a planilha e insere no banco apenas os concursos ainda não existentes.

    Retorna (quantidade_inserida, quantidade_total_na_planilha).
    """
    df = _read_sheet(file_path)
    existentes = get_existing_concursos()

    novos: list[Concurso] = []
    for _, row in df.iterrows():
        numero = int(row["Concurso"])
        if numero in existentes:
            continue
        dezenas = tuple(
            int(row[f"Bola{i}"]) for i in range(1, 7)
        )
        data_sorteio = str(row["Data do Sorteio"])
        novos.append(Concurso(numero, data_sorteio, dezenas))

    inseridos = insert_concursos(novos)
    return inseridos, len(df)
