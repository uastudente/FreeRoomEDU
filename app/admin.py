"""Backoffice do administrador: validação de pedidos (RF07, RF08)."""
from datetime import datetime, timedelta

from flask import (Blueprint, flash, redirect, render_template, request,
                   url_for)

from . import db
from .auth import role_required
from .formatos import ler_data, ler_periodo
from .models import (ESTADO_CONFIRMADA, ESTADO_PENDENTE, ESTADO_REJEITADA,
                     PERFIL_ADMIN, PERFIL_ESTUDANTE, Reserva, Utilizador)
from .services import (ErroReserva, agenda_dia, alterar_pedido, aprovar_pedido,
                       rejeitar_pedido, sobreposicao)

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _pedidos_de_estudantes():
    return (Reserva.query.join(Utilizador)
            .filter(Utilizador.perfil == PERFIL_ESTUDANTE))


@bp.route("/pedidos")
@role_required(PERFIL_ADMIN)
def pedidos():
    todos = _pedidos_de_estudantes().all()
    stats = {
        "total": len(todos),
        "pendentes": sum(r.estado == ESTADO_PENDENTE for r in todos),
        "confirmadas": sum(r.estado == ESTADO_CONFIRMADA for r in todos),
        "rejeitadas": sum(r.estado == ESTADO_REJEITADA for r in todos),
    }

    pesquisa = request.args.get("q", "").strip().lower()
    estado = request.args.get("estado", "")
    data_txt = request.args.get("data", "")

    lista = todos
    if pesquisa:
        lista = [r for r in lista
                 if pesquisa in r.utilizador.nome.lower()
                 or pesquisa in r.referencia.lower()]
    if estado in (ESTADO_PENDENTE, ESTADO_CONFIRMADA, ESTADO_REJEITADA):
        lista = [r for r in lista if r.estado == estado]
    if data_txt:
        try:
            dia = ler_data(data_txt)
            lista = [r for r in lista if r.inicio.date() == dia]
        except ValueError:
            flash("Data inválida.", "erro")

    # Pendentes primeiro; dentro de cada grupo, os mais recentes primeiro.
    lista.sort(key=lambda r: (r.estado != ESTADO_PENDENTE, -r.criada_em.timestamp()))
    return render_template("admin/pedidos.html", pedidos=lista, stats=stats,
                           pesquisa=pesquisa, estado=estado, data=data_txt)


@bp.route("/pedidos/<int:reserva_id>")
@role_required(PERFIL_ADMIN)
def analisar(reserva_id):
    r = db.get_or_404(Reserva, reserva_id)

    # Dia mostrado na agenda (por omissão o dia do pedido).
    try:
        dia = ler_data(request.args["dia"]) if "dia" in request.args else r.inicio.date()
    except ValueError:
        dia = r.inicio.date()

    conflito = sobreposicao(r.sala_id, r.inicio, r.fim, r.id)
    return render_template(
        "admin/analisar.html", r=r, dia=dia,
        dia_anterior=dia - timedelta(days=1), dia_seguinte=dia + timedelta(days=1),
        agenda=agenda_dia(r.sala, dia, r.id), conflito=conflito,
        pendente=r.estado == ESTADO_PENDENTE)


def _agir(reserva_id, acao, mensagem_ok):
    r = db.get_or_404(Reserva, reserva_id)
    try:
        acao(r)
        flash(mensagem_ok, "ok")
    except ErroReserva as e:
        flash(str(e), "erro")
    return r


@bp.post("/pedidos/<int:reserva_id>/aprovar")
@role_required(PERFIL_ADMIN)
def aprovar(reserva_id):
    r = _agir(reserva_id, aprovar_pedido, "Pedido aprovado. O estudante foi notificado.")
    return redirect(url_for("admin.analisar", reserva_id=r.id))


@bp.post("/pedidos/<int:reserva_id>/rejeitar")
@role_required(PERFIL_ADMIN)
def rejeitar(reserva_id):
    r = _agir(reserva_id, rejeitar_pedido, "Pedido rejeitado. O estudante foi notificado.")
    return redirect(url_for("admin.analisar", reserva_id=r.id))


@bp.post("/pedidos/<int:reserva_id>/alterar")
@role_required(PERFIL_ADMIN)
def alterar(reserva_id):
    r = db.get_or_404(Reserva, reserva_id)
    try:
        inicio, fim = ler_periodo(request.form.get("data", ""),
                                  request.form.get("inicio", ""),
                                  request.form.get("fim", ""))
        alterar_pedido(r, inicio, fim, request.form.get("motivo"))
        flash("Alteração guardada. O estudante foi notificado.", "ok")
    except ValueError:
        flash("Data ou hora inválida.", "erro")
    except ErroReserva as e:
        flash(str(e), "erro")
    return redirect(url_for("admin.analisar", reserva_id=r.id))
