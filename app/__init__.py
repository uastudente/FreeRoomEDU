"""Ponto de entrada da aplicação: a "application factory" create_app()."""
import os

from flask import Flask, render_template
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
login_manager.login_view = "auth.login"
login_manager.login_message = "Inicie sessão para continuar."


def create_app(config=None):
    app = Flask(__name__)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-troca-isto-em-producao"),
        SQLALCHEMY_DATABASE_URI="sqlite:///reservas.db",
        # Email (RF10). Se MAIL_SERVER não estiver definido, os emails ficam
        # apenas registados no log e as notificações aparecem na plataforma.
        MAIL_SERVER=os.environ.get("MAIL_SERVER"),
        MAIL_PORT=int(os.environ.get("MAIL_PORT", 587)),
        MAIL_USERNAME=os.environ.get("MAIL_USERNAME"),
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD"),
        MAIL_FROM=os.environ.get("MAIL_FROM", "freeroom@ua.pt"),
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from . import models  # noqa: F401
    from .formatos import registar_filtros
    from .routes import bp as main_bp
    from .auth import bp as auth_bp
    from .salas import bp as salas_bp
    from .reservas import bp as reservas_bp
    from .admin import bp as admin_bp
    from .seed import seed_command

    registar_filtros(app)
    for bp in (main_bp, auth_bp, salas_bp, reservas_bp, admin_bp):
        app.register_blueprint(bp)
    app.cli.add_command(seed_command)

    @app.context_processor
    def contexto_global():
        # Disponível em todos os templates: nº de notificações por ler (sino).
        from flask_login import current_user
        nao_lidas = 0
        if current_user.is_authenticated:
            nao_lidas = models.Notificacao.query.filter_by(
                utilizador_id=current_user.id, lida=False).count()
        return {"notificacoes_nao_lidas": nao_lidas}

    @app.errorhandler(403)
    def proibido(_e):
        return render_template("erro.html", codigo=403,
                               titulo="Acesso reservado",
                               texto="Não tem permissão para aceder a esta página."), 403

    @app.errorhandler(404)
    def nao_encontrado(_e):
        return render_template("erro.html", codigo=404,
                               titulo="Página não encontrada",
                               texto="O endereço pedido não existe."), 404

    with app.app_context():
        db.create_all()

    return app
