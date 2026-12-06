"""As minhas reservas, detalhe de uma reserva e notificações (US07, US09)."""
from flask import Blueprint, abort, render_template, request
from flask_login import current_user, login_required

from . import db
from .models import Notificacao, Reserva

bp = Blueprint("reservas", __name__)


@bp.route("/reservas")
@login_required
def minhas():
    reservas = (Reserva.query.filter_by(utilizador_id=current_user.id)
                .order_by(Reserva.inicio.desc()).all())
    return render_template("reservas/minhas.html", reservas=reservas)


@bp.route("/reservas/<int:reserva_id>")
@login_required
def detalhe(reserva_id):
    reserva = db.get_or_404(Reserva, reserva_id)
    # Só o próprio utilizador (ou um administrador) pode ver a reserva.
    if reserva.utilizador_id != current_user.id and not current_user.e_admin:
        abort(403)
    notificacao = (Notificacao.query.filter_by(reserva_id=reserva.id,
                                               utilizador_id=reserva.utilizador_id)
                   .order_by(Notificacao.criada_em).first())
    return render_template("reservas/detalhe.html", r=reserva,
                           notificacao=notificacao, novo=request.args.get("novo"))


@bp.route("/notificacoes")
@login_required
def notificacoes():
    itens = (Notificacao.query.filter_by(utilizador_id=current_user.id)
             .order_by(Notificacao.criada_em.desc()).all())
    por_ler = {n.id for n in itens if not n.lida}
    for n in itens:  # abrir a página marca tudo como lido
        n.lida = True
    db.session.commit()
    return render_template("reservas/notificacoes.html", itens=itens, por_ler=por_ler)
