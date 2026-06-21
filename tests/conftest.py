"""Fixtures compartilhadas entre todos os testes."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager

import pytest

from megasena import database


@pytest.fixture
def db(monkeypatch):
    """Banco SQLite in-memory com schema inicializado.

    Faz monkey-patch de database.get_connection para que todas as funções
    de banco usem a mesma conexão em memória durante o teste.
    """
    conn = sqlite3.connect(":memory:")
    conn.execute(database.SCHEMA)
    conn.commit()

    @contextmanager
    def fake_connection():
        yield conn
        conn.commit()

    monkeypatch.setattr(database, "get_connection", fake_connection)
    yield conn
    conn.close()