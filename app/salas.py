"""Consulta de salas, disponibilidade e reserva (RF01, RF04, RF06, RF09)."""
from datetime import datetime, timedelta

from flask import (Blueprint, abort, flash, jsonify, redirect, render_template,
                   request, url_for)
from flask_login import current_user, login_required

from . import db
from .auth import role_required
from .formatos import duracao, intervalo, ler_data, ler_periodo
from .models import PERFIL_ADMIN, Sala
from .services import ErroReserva, agenda_dia, criar_reserva, sobreposicao

bp = Blueprint("salas", __name__, url_prefix="/salas")

CAPACIDADES = [0, 10, 20, 24, 30, 40, 50]


def _periodo_da_query(padrao_inicio="09:00", padrao_fim="11:00"):
    """Lê data/início/fim da query string; se faltarem ou forem inválidos usa
    valores por omissão (amanhã, 09:00–11:00). Devolve (data_txt, ini, fim, inicio, fim, erro)."""
    amanha = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    data_txt = request.args.get("data") or amanha
    ini_txt = request.args.get("inicio") or padrao_inicio
    fim_txt = request.args.get("fim") or padrao_fim
    erro = None
    try:
        inicio, fim = ler_periodo(data_txt, ini_txt, fim_txt)
        if fim <= inicio:
            erro = "A hora de fim tem de ser posterior à hora de início."
    except ValueError:
        inicio = fim = None
        erro = "Data ou hora inválida."
    return data_txt, ini_txt, fim_txt, inicio, fim, erro


@bp.route("/")
@login_required
def consultar():
    data_txt, ini_txt, fim_txt, inicio, fim, erro = _periodo_da_query()
    if erro:
        flash(erro, "erro")
        data_txt = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        ini_txt, fim_txt = "09:00", "11:00"
        inicio, fim = ler_periodo(data_txt, ini_txt, fim_txt)

    cap_min = request.args.get("capacidade", type=int) or 0
    quer_projetor = request.args.get("projetor") == "1"
    quer_pcs = request.args.get("computadores") == "1"
    so_livres = request.args.get("livres") == "1"

    q = Sala.query.filter(Sala.capacidade >= cap_min)
    if quer_projetor:
        q = q.filter(Sala.projetor.is_(True))
    if quer_pcs:
        q = q.filter(Sala.computadores > 0)

    resultados = [{"sala": s, "conflito": sobreposicao(s.id, inicio, fim)}
                  for s in q.order_by(Sala.numero).all()]
    if so_livres:
        resultados = [r for r in resultados if not r["conflito"]]
    resultados.sort(key=lambda r: r["conflito"] is not None)  # livres primeiro

    livres = sum(1 for r in resultados if not r["conflito"])
    return render_template(
        "salas/consultar.html", resultados=resultados, livres=livres,
        data=data_txt, ini=ini_txt, fim=fim_txt, inicio=inicio, fim_dt=fim,
        cap_min=cap_min, capacidades=CAPACIDADES, quer_projetor=quer_projetor,
        quer_pcs=quer_pcs, so_livres=so_livres)


@bp.route("/<int:sala_id>/reservar", methods=["GET", "POST"])
@login_required
def reservar(sala_id):
    sala = db.get_or_404(Sala, sala_id)

    if request.method == "POST":
        if current_user.perfil == PERFIL_ADMIN:
            abort(403)
        data_txt = request.form.get("data", "")
        ini_txt = request.form.get("inicio", "")
        fim_txt = request.form.get("fim", "")
        try:
            inicio, fim = ler_periodo(data_txt, ini_txt, fim_txt)
            reserva = criar_reserva(current_user, sala, inicio, fim,
                                    request.form.get("finalidade"))
        except ValueError:
            flash("Data ou hora inválida.", "erro")
        except ErroReserva as e:
            flash(str(e), "erro")
        else:
            return redirect(url_for("reservas.detalhe", reserva_id=reserva.id, novo=1))
        finalidade = request.form.get("finalidade", "")
    else:
        data_txt, ini_txt, fim_txt, *_ = _periodo_da_query()
        finalidade = ""

    # Estado do período escolhido, mostrado ao abrir a página.
    estado = _estado_periodo(sala, data_txt, ini_txt, fim_txt)
    try:
        agenda = agenda_dia(sala, ler_data(data_txt))
        selecao = ler_periodo(data_txt, ini_txt, fim_txt)
    except ValueError:
        agenda, selecao = [], None
    return render_template("salas/reservar.html", sala=sala, data=data_txt,
                           ini=ini_txt, fim=fim_txt, finalidade=finalidade,
                           estado=estado, agenda=agenda, selecao=selecao)


def _estado_periodo(sala, data_txt, ini_txt, fim_txt):
    try:
        inicio, fim = ler_periodo(data_txt, ini_txt, fim_txt)
    except ValueError:
        return {"ok": False, "mensagem": "Data ou hora inválida.", "duracao": "—"}
    if fim <= inicio:
        return {"ok": False, "mensagem": "A hora de fim tem de ser posterior à de início.",
                "duracao": "—"}
    dur = duracao((fim - inicio).total_seconds() // 60)
    c = sobreposicao(sala.id, inicio, fim)
    if c:
        return {"ok": False, "duracao": dur,
                "mensagem": f"{intervalo(inicio, fim)} · Sobreposição com "
                            f"{c.motivo.lower()} ({intervalo(c.inicio, c.fim)})"}
    return {"ok": True, "duracao": dur,
            "mensagem": f"{intervalo(inicio, fim)} · Sem sobreposição com outras reservas"}


@bp.route("/<int:sala_id>/disponibilidade")
@login_required
def disponibilidade(sala_id):
    """API JSON usada pela página de reserva para validar o período em tempo real."""
    sala = db.get_or_404(Sala, sala_id)
    data_txt, ini_txt, fim_txt, *_ = _periodo_da_query()
    return jsonify(_estado_periodo(sala, data_txt, ini_txt, fim_txt))
