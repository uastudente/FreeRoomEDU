"""Teste de fumo: a app arranca, o seed funciona e a página inicial responde."""
import pytest

from app import create_app, db
from app.models import Sala, Utilizador
from app.seed import seed_command


@pytest.fixture
def app():
    # Base de dados em memória: cada teste começa limpo e não toca nos dados reais.
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    yield app


def test_seed_e_pagina_inicial(app):
    runner = app.test_cli_runner()
    assert runner.invoke(seed_command).exit_code == 0

    with app.app_context():
        assert Sala.query.count() == 4
        admin = Utilizador.query.filter_by(login="admin").first()
        assert admin.check_password("admin123")
        assert not admin.check_password("errada")

    resposta = app.test_client().get("/")
    assert resposta.status_code == 200
    assert b"4.2.15" in resposta.data
