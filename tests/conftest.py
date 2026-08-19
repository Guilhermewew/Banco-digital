import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

from app.banco import Banco


@pytest.fixture()
def banco(tmp_path):
    """Um Banco novo, com SQLite temporário, isolado por teste."""
    db_path = tmp_path / "teste.db"
    return Banco("Banco de Teste", db_path=db_path)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """TestClient da API, apontando para um banco de dados temporário."""
    db_path = tmp_path / "teste_api.db"
    import app.main as main_module

    main_module.banco = Banco("Banco de Teste", db_path=db_path)
    return TestClient(main_module.app)
