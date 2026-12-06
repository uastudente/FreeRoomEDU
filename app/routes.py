"""Rotas gerais: página inicial (redireciona conforme o perfil) e privacidade."""
from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user, login_required

bp = Blueprint("main", __name__)


@bp.route("/")
@login_required
def inicio():
    if current_user.e_admin:
        return redirect(url_for("admin.pedidos"))
    return redirect(url_for("salas.consultar"))


@bp.route("/privacidade")
def privacidade():
    return render_template("privacidade.html")
