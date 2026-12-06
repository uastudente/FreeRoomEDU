"""Dados de demonstração.

Uso:  flask --app app seed            (acrescenta o que faltar)
      flask --app app seed --reset    (apaga tudo e recomeça)
Como não há registo público (o acesso é atribuído pela instituição), é assim
que se criam as contas.
"""
from datetime import datetime, timedelta

import click
from flask.cli import with_appcontext

from . import db
from .models import (ESTADO_CONFIRMADA, ESTADO_PENDENTE, ESTADO_REJEITADA,
                     PERFIL_ADMIN, PERFIL_ESTUDANTE, PERFIL_PROFESSOR, Bloqueio,
                     Notificacao, Reserva, Sala, Utilizador)

PASSWORD = "freeroom2026"

UTILIZADORES = [
    ("Sofia Almeida", "sofia.almeida@ua.pt", PERFIL_ADMIN),
    ("Miguel Costa", "miguel.costa@ua.pt", PERFIL_PROFESSOR),
    ("Inês Martins", "ines.martins@ua.pt", PERFIL_ESTUDANTE),
    ("João Ferreira", "joao.ferreira@ua.pt", PERFIL_ESTUDANTE),
    ("Beatriz Silva", "beatriz.silva@ua.pt", PERFIL_ESTUDANTE),
    ("Tiago Santos", "tiago.santos@ua.pt", PERFIL_ESTUDANTE),
]

# numero, edificio, piso, capacidade, projetor, computadores
SALAS = [
    ("A.1.12", "Edifício de Ensino A", 1, 32, True, 16),
    ("A.2.04", "Edifício de Ensino A", 2, 28, True, 14),
    ("B.0.08", "Edifício de Ensino B", 0, 40, True, 20),
    ("B.1.06", "Edifício de Ensino B", 1, 36, True, 18),
    ("B.2.10", "Edifício de Ensino B", 2, 20, False, 0),
]


def _hora(dia, h):
    return datetime(dia.year, dia.month, dia.day, h)


@click.command("seed")
@click.option("--reset", is_flag=True, help="Apaga todos os dados antes de criar.")
@with_appcontext
def seed_command(reset):
    """Cria utilizadores, salas e pedidos de exemplo."""
    if reset:
        db.drop_all()
        db.create_all()

    for nome, email, perfil in UTILIZADORES:
        if not Utilizador.query.filter_by(email=email).first():
            u = Utilizador(nome=nome, email=email, perfil=perfil)
            u.set_password(PASSWORD)
            db.session.add(u)
    for numero, edificio, piso, cap, proj, pcs in SALAS:
        if not Sala.query.filter_by(numero=numero).first():
            db.session.add(Sala(numero=numero, edificio=edificio, piso=piso,
                                capacidade=cap, projetor=proj, computadores=pcs))
    db.session.commit()

    if Reserva.query.count() == 0:
        amanha = (datetime.now() + timedelta(days=1)).date()
        dep = amanha + timedelta(days=1)
        sala = {s.numero: s for s in Sala.query.all()}
        u = {x.email.split("@")[0]: x for x in Utilizador.query.all()}

        db.session.add_all([
            # Aula fixa que bloqueia a A.1.12 de manhã (aparece como "Ocupada").
            Bloqueio(sala=sala["A.1.12"], motivo="Aula", inicio=_hora(amanha, 10), fim=_hora(amanha, 12)),
            Bloqueio(sala=sala["B.2.10"], motivo="Manutenção", inicio=_hora(dep, 9), fim=_hora(dep, 13)),
            # Reserva direta de um professor.
            Reserva(utilizador=u["miguel.costa"], sala=sala["B.1.06"], inicio=_hora(amanha, 14),
                    fim=_hora(amanha, 16), finalidade="Aula de apoio · Comunicação Organizacional",
                    estado=ESTADO_CONFIRMADA),
            # Pedidos de estudantes.
            Reserva(utilizador=u["ines.martins"], sala=sala["A.1.12"], inicio=_hora(amanha, 14),
                    fim=_hora(amanha, 16), finalidade="Trabalho de grupo · Comunicação Organizacional"),
            Reserva(utilizador=u["joao.ferreira"], sala=sala["B.0.08"], inicio=_hora(amanha, 16),
                    fim=_hora(amanha, 18), finalidade="Estudo para exame"),
            Reserva(utilizador=u["beatriz.silva"], sala=sala["A.2.04"], inicio=_hora(dep, 11),
                    fim=_hora(dep, 12), finalidade="Ensaio de apresentação"),
            Reserva(utilizador=u["tiago.santos"], sala=sala["B.1.06"], inicio=_hora(dep, 14),
                    fim=_hora(dep, 16), finalidade="Reunião de projeto"),
            Reserva(utilizador=u["ines.martins"], sala=sala["A.2.04"], inicio=_hora(dep, 10),
                    fim=_hora(dep, 12), finalidade="Revisões de Programação",
                    estado=ESTADO_CONFIRMADA),
            Reserva(utilizador=u["ines.martins"], sala=sala["A.1.12"], inicio=_hora(amanha, 10),
                    fim=_hora(amanha, 12), finalidade="Trabalho de grupo", estado=ESTADO_REJEITADA),
        ])
        db.session.commit()

        # Notificações de demonstração para os pedidos dos estudantes (RF10).
        titulos = {ESTADO_PENDENTE: "recebido", ESTADO_CONFIRMADA: "aprovado",
                   ESTADO_REJEITADA: "rejeitado"}
        for r in Reserva.query.join(Utilizador).filter(Utilizador.perfil == PERFIL_ESTUDANTE):
            db.session.add(Notificacao(
                utilizador=r.utilizador, reserva_id=r.id,
                titulo=f"Pedido {r.referencia} {titulos[r.estado]}",
                mensagem=f"Pedido para a sala {r.sala.numero} · {r.inicio:%d/%m/%Y} "
                         f"{r.inicio:%H:%M}–{r.fim:%H:%M}. Estado: {r.estado}."))
        db.session.commit()

    click.echo(f"Base de dados preenchida. Palavra-passe de todas as contas: {PASSWORD}")
