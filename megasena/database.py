"""Camada de acesso ao SQLite que guarda os concursos da Mega-Sena.

Requisitos atendidos:
3. Tabela `concursos`, em SQLite, com todos os concursos e dezenas.
4. Banco criado automaticamente em `results/megasena.db`, se não existir.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass

from .paths import DB_PATH, ensure_results_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS concursos (
    concurso INTEGER PRIMARY KEY,
    data_sorteio TEXT NOT NULL,
    bola1 INTEGER NOT NULL,
    bola2 INTEGER NOT NULL,
    bola3 INTEGER NOT NULL,
    bola4 INTEGER NOT NULL,
    bola5 INTEGER NOT NULL,
    bola6 INTEGER NOT NULL
);
"""


@dataclass(frozen=True)
class Concurso:
    concurso: int
    data_sorteio: str
    dezenas: tuple[int, int, int, int, int, int]


@contextmanager
def get_connection():
    ensure_results_dir()
    conn = sqlite3.connect(DB_PATH)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Cria a tabela `concursos` caso ainda não exista (requisito 4)."""
    with get_connection() as conn:
        conn.execute(SCHEMA)


def get_existing_concursos() -> set[int]:
    with get_connection() as conn:
        rows = conn.execute("SELECT concurso FROM concursos").fetchall()
    return {r[0] for r in rows}


def insert_concursos(rows: list[Concurso]) -> int:
    """Insere apenas concursos cujo número ainda não exista na tabela.

    Retorna a quantidade efetivamente inserida (requisito 5).
    """
    if not rows:
        return 0
    with get_connection() as conn:
        cur = conn.executemany(
            """
            INSERT OR IGNORE INTO concursos
                (concurso, data_sorteio, bola1, bola2, bola3, bola4, bola5, bola6)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (c.concurso, c.data_sorteio, *c.dezenas)
                for c in rows
            ],
        )
        return cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else len(rows)


def insert_single_concurso(concurso: Concurso) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO concursos
                (concurso, data_sorteio, bola1, bola2, bola3, bola4, bola5, bola6)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (concurso.concurso, concurso.data_sorteio, *concurso.dezenas),
        )


def get_all_concursos() -> list[Concurso]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT concurso, data_sorteio, bola1, bola2, bola3, bola4, bola5, bola6 "
            "FROM concursos ORDER BY concurso"
        ).fetchall()
    return [Concurso(r[0], r[1], tuple(r[2:8])) for r in rows]


def get_min_max_concurso() -> tuple[int | None, int | None]:
    with get_connection() as conn:
        row = conn.execute("SELECT MIN(concurso), MAX(concurso) FROM concursos").fetchone()
    return row[0], row[1]


def get_missing_concursos() -> list[int]:
    """Requisito 6: concursos ausentes na sequência min..max."""
    cmin, cmax = get_min_max_concurso()
    if cmin is None:
        return []
    existing = get_existing_concursos()
    return [c for c in range(cmin, cmax + 1) if c not in existing]


def count_concursos() -> int:
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM concursos").fetchone()[0]
