import pytest

from app import create_app
from app.seed import seed_command


@pytest.fixture
def app():
    # BD em memória: cada teste começa limpo e não toca nos dados reais.
    app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False,
                      "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    assert app.test_cli_runner().invoke(seed_command).exit_code == 0
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def entrar(client, email, password="freeroom2026"):
    return client.post("/login", data={"email": email, "password": password},
                       follow_redirects=True)
