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


def _validate_row(row: pd.Series, linha: int) -> str | None:
    """Valida um registro da planilha. Retorna descrição do erro ou None se válido."""

    # Número do concurso
    try:
        numero = int(row["Concurso"])
        if numero <= 0:
            return f"Linha {linha}: número de concurso inválido ({row['Concurso']})"
    except (ValueError, TypeError):
        return f"Linha {linha}: número de concurso não é inteiro ({row['Concurso']})"

    # Data do sorteio
    data = row["Data do Sorteio"]
    if pd.isna(data) or str(data).strip() in ("", "NaT", "nat", "nan"):
        return f"Concurso {numero}: data do sorteio ausente ou inválida"

    # Dezenas (intervalo e unicidade)
    dezenas: list[int] = []
    for i in range(1, 7):
        col = f"Bola{i}"
        try:
            d = int(row[col])
        except (ValueError, TypeError):
            return f"Concurso {numero}: {col} não é um inteiro válido ({row[col]})"
        if not 1 <= d <= 60:
            return f"Concurso {numero}: {col}={d} fora do intervalo 1–60"
        dezenas.append(d)

    if len(set(dezenas)) != 6:
        dupl = [d for d in dezenas if dezenas.count(d) > 1]
        return f"Concurso {numero}: dezenas repetidas na linha {dezenas} (duplicatas: {sorted(set(dupl))})"

    return None


def load_excel_to_db(file_path: str) -> tuple[int, int, list[str]]:
    """Lê a planilha, valida cada linha e insere no banco os concursos novos e válidos.

    Retorna (quantidade_inserida, quantidade_total_na_planilha, avisos).
    `avisos` é a lista de descrições das linhas ignoradas por dados inválidos.
    """
    df = _read_sheet(file_path)
    existentes = get_existing_concursos()

    novos: list[Concurso] = []
    avisos: list[str] = []

    for idx, (_, row) in enumerate(df.iterrows()):
        linha_excel = idx + 2  # linha 1 é o cabeçalho
        erro = _validate_row(row, linha_excel)
        if erro:
            avisos.append(erro)
            continue

        numero = int(row["Concurso"])
        if numero in existentes:
            continue

        dezenas = tuple(int(row[f"Bola{i}"]) for i in range(1, 7))
        data_sorteio = str(row["Data do Sorteio"])
        novos.append(Concurso(numero, data_sorteio, dezenas))

    inseridos = insert_concursos(novos)
    return inseridos, len(df), avisos