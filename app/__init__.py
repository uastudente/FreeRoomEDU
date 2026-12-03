"""Ponto de entrada da aplicação.

Aqui está a "application factory": a função create_app() que constrói e
configura a aplicação Flask. Quando corres `flask --app app run`, o Flask
procura esta função e chama-a.
"""
import os

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

# As extensões são criadas aqui, sem aplicação associada, e só são ligadas
# à aplicação dentro de create_app(). Assim podem ser importadas por outros
# ficheiros (ex.: models.py faz `from . import db`) sem imports circulares.
db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "main.index"  # para onde mandar quem não fez login
                                         # (será trocado pela página de login)


def create_app(config=None):
    app = Flask(__name__)

    # --- Configuração ---------------------------------------------------
    app.config.from_mapping(
        # Chave usada para assinar as sessões (cookies). Em produção deve vir
        # de uma variável de ambiente e nunca ficar no código.
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-troca-isto-em-producao"),
        # SQLite: um ficheiro dentro da pasta instance/. Não precisa de servidor.
        SQLALCHEMY_DATABASE_URI="sqlite:///reservas.db",
    )
    if config:  # permite aos testes sobrepor a configuração
        app.config.update(config)

    # --- Ligar extensões à aplicação -------------------------------------
    db.init_app(app)
    login_manager.init_app(app)

    # --- Modelos, rotas e comandos ---------------------------------------
    from . import models  # noqa: F401  (importar regista as tabelas no db)
    from .routes import bp as main_bp
    from .seed import seed_command

    app.register_blueprint(main_bp)
    app.cli.add_command(seed_command)

    # Cria as tabelas se ainda não existirem.
    with app.app_context():
        db.create_all()

    return app
