"""Testes para megasena/database.py."""
from __future__ import annotations

from megasena.database import (
    Concurso,
    count_concursos,
    get_all_concursos,
    get_existing_concursos,
    get_min_max_concurso,
    get_missing_concursos,
    init_db,
    insert_concursos,
    insert_single_concurso,
)


def _c(n: int, date: str = "2024-01-01", dezenas: tuple = (1, 2, 3, 4, 5, 6)) -> Concurso:
    return Concurso(n, date, dezenas)


# ---------------------------------------------------------------------------
# init_db
# ---------------------------------------------------------------------------

def test_init_db_is_idempotent(db):
    init_db()
    init_db()
    assert count_concursos() == 0


# ---------------------------------------------------------------------------
# insert_concursos / get_all_concursos
# ---------------------------------------------------------------------------

def test_insert_and_retrieve_ordered(db):
    insert_concursos([_c(3), _c(1), _c(2)])
    todos = get_all_concursos()
    assert [c.concurso for c in todos] == [1, 2, 3]


def test_insert_preserves_fields(db):
    insert_concursos([Concurso(7, "2024-06-01", (10, 20, 30, 40, 50, 60))])
    c = get_all_concursos()[0]
    assert c.concurso == 7
    assert c.data_sorteio == "2024-06-01"
    assert c.dezenas == (10, 20, 30, 40, 50, 60)


def test_insert_concursos_idempotent(db):
    insert_concursos([_c(1)])
    insert_concursos([_c(1)])          # INSERT OR IGNORE: não duplica
    assert count_concursos() == 1


def test_insert_empty_list(db):
    n = insert_concursos([])
    assert n == 0
    assert count_concursos() == 0


# ---------------------------------------------------------------------------
# get_existing_concursos
# ---------------------------------------------------------------------------

def test_get_existing_concursos_empty(db):
    assert get_existing_concursos() == set()


def test_get_existing_concursos(db):
    insert_concursos([_c(5), _c(10), _c(15)])
    assert get_existing_concursos() == {5, 10, 15}


# ---------------------------------------------------------------------------
# get_min_max_concurso
# ---------------------------------------------------------------------------

def test_get_min_max_empty(db):
    assert get_min_max_concurso() == (None, None)


def test_get_min_max(db):
    insert_concursos([_c(3), _c(7), _c(5)])
    assert get_min_max_concurso() == (3, 7)


# ---------------------------------------------------------------------------
# get_missing_concursos
# ---------------------------------------------------------------------------

def test_get_missing_empty_db(db):
    assert get_missing_concursos() == []


def test_get_missing_no_gaps(db):
    insert_concursos([_c(1), _c(2), _c(3)])
    assert get_missing_concursos() == []


def test_get_missing_with_gaps(db):
    insert_concursos([_c(1), _c(3), _c(5)])
    assert get_missing_concursos() == [2, 4]


# ---------------------------------------------------------------------------
# insert_single_concurso (INSERT OR REPLACE)
# ---------------------------------------------------------------------------

def test_insert_single_replaces(db):
    insert_concursos([Concurso(1, "2024-01-01", (1, 2, 3, 4, 5, 6))])
    insert_single_concurso(Concurso(1, "2024-06-01", (7, 8, 9, 10, 11, 12)))
    todos = get_all_concursos()
    assert len(todos) == 1
    assert todos[0].data_sorteio == "2024-06-01"
    assert todos[0].dezenas == (7, 8, 9, 10, 11, 12)


# ---------------------------------------------------------------------------
# count_concursos
# ---------------------------------------------------------------------------

def test_count_concursos(db):
    assert count_concursos() == 0
    insert_concursos([_c(1), _c(2), _c(3)])
    assert count_concursos() == 3