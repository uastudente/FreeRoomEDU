"""Autenticação e controlo de acesso (RF02, RF03, RNF03, RNF04)."""
from functools import wraps

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)
from flask_login import current_user, login_required, login_user, logout_user

from .models import Utilizador

bp = Blueprint("auth", __name__)


def role_required(*perfis):
    """Só deixa passar utilizadores autenticados com um dos perfis indicados."""
    def decorador(f):
        @wraps(f)
        @login_required
        def embrulho(*args, **kwargs):
            if current_user.perfil not in perfis:
                abort(403)
            return f(*args, **kwargs)
        return embrulho
    return decorador


def _destino_seguro(destino):
    # Só aceita caminhos internos (evita redirecionar para sites externos).
    return destino if destino and destino.startswith("/") and not destino.startswith("//") else None


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.inicio"))
    erro = None
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        utilizador = Utilizador.query.filter_by(email=email).first()
        if utilizador and utilizador.check_password(request.form.get("password", "")):
            login_user(utilizador)
            return redirect(_destino_seguro(request.args.get("next")) or url_for("main.inicio"))
        erro = "Email ou palavra-passe incorretos."
    return render_template("login.html", erro=erro, email=email)


@bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("Sessão terminada.", "info")
    return redirect(url_for("auth.login"))
