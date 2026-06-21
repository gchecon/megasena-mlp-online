"""Testes para megasena/loader.py."""
from __future__ import annotations

import pandas as pd
import pytest

from megasena.database import get_all_concursos
from megasena.loader import PlanilhaInvalidaError, load_excel_to_db


def _make_xlsx(path: str, rows: list[tuple], extra_col: bool = True) -> None:
    """Cria um xlsx mínimo no formato Caixa."""
    data = {
        "Concurso":        [r[0] for r in rows],
        "Data do Sorteio": [r[1] for r in rows],
        "Bola1":           [r[2] for r in rows],
        "Bola2":           [r[3] for r in rows],
        "Bola3":           [r[4] for r in rows],
        "Bola4":           [r[5] for r in rows],
        "Bola5":           [r[6] for r in rows],
        "Bola6":           [r[7] for r in rows],
    }
    if extra_col:
        data["Coluna Extra"] = [0] * len(rows)
    pd.DataFrame(data).to_excel(path, index=False)


_ROWS = [
    (1, "2024-01-01", 1, 2, 3, 4, 5, 6),
    (2, "2024-01-08", 7, 8, 9, 10, 11, 12),
    (3, "2024-01-15", 13, 14, 15, 16, 17, 18),
]


# ---------------------------------------------------------------------------
# Carga normal
# ---------------------------------------------------------------------------

def test_load_inserts_all_rows(db, tmp_path):
    xlsx = str(tmp_path / "megasena.xlsx")
    _make_xlsx(xlsx, _ROWS)
    inseridos, total, avisos = load_excel_to_db(xlsx)
    assert total == 3
    assert inseridos == 3
    assert avisos == []
    assert len(get_all_concursos()) == 3


def test_load_preserves_dezenas(db, tmp_path):
    xlsx = str(tmp_path / "megasena.xlsx")
    _make_xlsx(xlsx, [(42, "2024-03-01", 5, 15, 25, 35, 45, 55)])
    load_excel_to_db(xlsx)
    c = get_all_concursos()[0]
    assert c.concurso == 42
    assert c.dezenas == (5, 15, 25, 35, 45, 55)


def test_load_is_idempotent(db, tmp_path):
    xlsx = str(tmp_path / "megasena.xlsx")
    _make_xlsx(xlsx, _ROWS)
    load_excel_to_db(xlsx)
    _, total2, avisos = load_excel_to_db(xlsx)
    assert total2 == 3
    assert avisos == []
    assert len(get_all_concursos()) == 3


def test_load_inserts_only_new_rows(db, tmp_path):
    xlsx1 = str(tmp_path / "part1.xlsx")
    xlsx2 = str(tmp_path / "part2.xlsx")
    _make_xlsx(xlsx1, _ROWS[:2])
    _make_xlsx(xlsx2, _ROWS)
    load_excel_to_db(xlsx1)
    inseridos, total, avisos = load_excel_to_db(xlsx2)
    assert total == 3
    assert inseridos == 1
    assert avisos == []
    assert len(get_all_concursos()) == 3


def test_load_extra_columns_are_ignored(db, tmp_path):
    xlsx = str(tmp_path / "megasena.xlsx")
    _make_xlsx(xlsx, _ROWS[:1], extra_col=True)
    inseridos, _, avisos = load_excel_to_db(xlsx)
    assert inseridos == 1
    assert avisos == []


# ---------------------------------------------------------------------------
# Erros estruturais (PlanilhaInvalidaError)
# ---------------------------------------------------------------------------

def test_load_missing_columns_raises(tmp_path):
    xlsx = str(tmp_path / "bad.xlsx")
    pd.DataFrame({"Foo": [1], "Bar": [2]}).to_excel(xlsx, index=False)
    with pytest.raises(PlanilhaInvalidaError, match="colunas"):
        load_excel_to_db(xlsx)


# ---------------------------------------------------------------------------
# Validação de valores — linhas inválidas são ignoradas com aviso
# ---------------------------------------------------------------------------

def _xlsx_with_override(tmp_path, base_row: tuple, overrides: dict) -> str:
    """Cria xlsx de uma linha com campos sobrescritos para simular dados ruins."""
    data = {
        "Concurso":        [base_row[0]],
        "Data do Sorteio": [base_row[1]],
        "Bola1": [base_row[2]], "Bola2": [base_row[3]],
        "Bola3": [base_row[4]], "Bola4": [base_row[5]],
        "Bola5": [base_row[6]], "Bola6": [base_row[7]],
    }
    for k, v in overrides.items():
        data[k] = [v]
    path = str(tmp_path / "test.xlsx")
    pd.DataFrame(data).to_excel(path, index=False)
    return path


_BASE = (1, "2024-01-01", 1, 2, 3, 4, 5, 6)


def test_dezena_above_60_is_ignored(db, tmp_path):
    xlsx = _xlsx_with_override(tmp_path, _BASE, {"Bola6": 61})
    inseridos, total, avisos = load_excel_to_db(xlsx)
    assert inseridos == 0
    assert total == 1
    assert len(avisos) == 1
    assert "61" in avisos[0]
    assert len(get_all_concursos()) == 0


def test_dezena_zero_is_ignored(db, tmp_path):
    xlsx = _xlsx_with_override(tmp_path, _BASE, {"Bola1": 0})
    _, _, avisos = load_excel_to_db(xlsx)
    assert len(avisos) == 1
    assert "0" in avisos[0]


def test_dezena_negative_is_ignored(db, tmp_path):
    xlsx = _xlsx_with_override(tmp_path, _BASE, {"Bola3": -5})
    _, _, avisos = load_excel_to_db(xlsx)
    assert len(avisos) == 1


def test_duplicate_dezenas_in_row_is_ignored(db, tmp_path):
    xlsx = _xlsx_with_override(tmp_path, _BASE, {"Bola6": 1})  # Bola1 = Bola6 = 1
    _, _, avisos = load_excel_to_db(xlsx)
    assert len(avisos) == 1
    assert "repetidas" in avisos[0].lower() or "duplicat" in avisos[0].lower()


def test_missing_date_is_ignored(db, tmp_path):
    xlsx = _xlsx_with_override(tmp_path, _BASE, {"Data do Sorteio": None})
    _, _, avisos = load_excel_to_db(xlsx)
    assert len(avisos) == 1
    assert "data" in avisos[0].lower()


def test_mixed_valid_and_invalid_rows(db, tmp_path):
    """Linhas inválidas são puladas; as válidas são inseridas normalmente."""
    rows = [
        (1, "2024-01-01", 1, 2, 3, 4, 5, 6),    # válida
        (2, "2024-01-08", 7, 8, 9, 10, 11, 99),  # Bola6=99 → inválida
        (3, "2024-01-15", 13, 14, 15, 16, 17, 18), # válida
    ]
    xlsx = str(tmp_path / "mixed.xlsx")
    _make_xlsx(xlsx, rows, extra_col=False)
    inseridos, total, avisos = load_excel_to_db(xlsx)
    assert total == 3
    assert inseridos == 2
    assert len(avisos) == 1
    concursos = [c.concurso for c in get_all_concursos()]
    assert concursos == [1, 3]