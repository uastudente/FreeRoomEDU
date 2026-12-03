"""Rotas = o que acontece quando o browser pede um endereço (URL).

Uma rota liga um URL a uma função. A função devolve a resposta (normalmente
uma página HTML gerada a partir de um template).
"""
from flask import Blueprint, render_template

from .models import Sala

# Um Blueprint agrupa rotas relacionadas. Mais tarde teremos outros
# (auth, reservas, admin), cada um no seu ficheiro.
bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    salas = Sala.query.order_by(Sala.numero).all()
    return render_template("index.html", salas=salas)
