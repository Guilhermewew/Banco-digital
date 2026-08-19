"""
Camada de persistência em SQLite para o Banco Digital.

Mantida propositalmente simples (sqlite3 puro, sem ORM) para deixar
explícito o schema e as queries — mesma abordagem usada nos outros
projetos do portfólio.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "banco_digital.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS clientes (
    cpf TEXT PRIMARY KEY,
    nome TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS contas (
    numero INTEGER PRIMARY KEY AUTOINCREMENT,
    cpf_cliente TEXT NOT NULL,
    tipo TEXT NOT NULL,
    saldo REAL NOT NULL DEFAULT 0,
    limite REAL NOT NULL DEFAULT 0,
    taxa_rendimento REAL NOT NULL DEFAULT 0,
    FOREIGN KEY (cpf_cliente) REFERENCES clientes (cpf)
);

CREATE TABLE IF NOT EXISTS transacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero_conta INTEGER NOT NULL,
    tipo TEXT NOT NULL,
    valor REAL NOT NULL,
    saldo_apos REAL NOT NULL,
    descricao TEXT,
    data TEXT NOT NULL,
    FOREIGN KEY (numero_conta) REFERENCES contas (numero)
);
"""


@contextmanager
def get_connection(db_path: Path | str = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path | str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA)
