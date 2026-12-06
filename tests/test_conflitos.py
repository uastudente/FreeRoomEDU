"""Regras de negócio: conflitos (RF05/RNF02), reserva direta, pedidos e decisão."""
from datetime import datetime, timedelta

import pytest

from app import db
from app.models import Sala, Utilizador
from app.services import (ErroReserva, alterar_pedido, aprovar_pedido,
                          criar_reserva, rejeitar_pedido, sobreposicao)


def amanha(h, m=0):
    d = datetime.now() + timedelta(days=1)
    return datetime(d.year, d.month, d.day, h, m)


def pessoa(email):
    return Utilizador.query.filter_by(email=email).first()


def sala(numero):
    return Sala.query.filter_by(numero=numero).first()


def test_bloqueio_conta_como_ocupado(app):
    with app.app_context():
        c = sobreposicao(sala("A.1.12").id, amanha(11), amanha(13))
        assert c and c.motivo == "Aula"          # bloqueio 10–12


def test_periodos_adjacentes_nao_sao_conflito(app):
    with app.app_context():
        assert sobreposicao(sala("A.1.12").id, amanha(12), amanha(13)) is None
        assert sobreposicao(sala("A.1.12").id, amanha(9), amanha(10)) is None


def test_professor_reserva_direta_e_bloqueia_sobreposicao(app):
    with app.app_context():
        prof, s = pessoa("miguel.costa@ua.pt"), sala("B.2.10")
        r = criar_reserva(prof, s, amanha(18), amanha(19), "Aula")
        assert r.estado == "confirmada"
        with pytest.raises(ErroReserva):
            criar_reserva(prof, s, amanha(18, 30), amanha(19, 30), "Outra aula")


def test_estudante_cria_pedido_pendente_que_nao_bloqueia(app):
    with app.app_context():
        s = sala("B.2.10")
        r1 = criar_reserva(pessoa("ines.martins@ua.pt"), s, amanha(16), amanha(17), "Grupo")
        r2 = criar_reserva(pessoa("tiago.santos@ua.pt"), s, amanha(16), amanha(17), "Outro")
        assert r1.estado == r2.estado == "pendente"
        # Aprovar o primeiro bloqueia a aprovação do segundo (RF05).
        aprovar_pedido(r1)
        with pytest.raises(ErroReserva):
            aprovar_pedido(r2)
        assert r2.estado == "pendente"


def test_rejeitar_e_notificar(app):
    with app.app_context():
        ines = pessoa("ines.martins@ua.pt")
        r = criar_reserva(ines, sala("B.2.10"), amanha(15), amanha(16), "Grupo")
        antes = len(ines.notificacoes)
        rejeitar_pedido(r)
        assert r.estado == "rejeitada" and len(ines.notificacoes) == antes + 1
        with pytest.raises(ErroReserva):      # já decidido
            aprovar_pedido(r)


def test_alterar_pedido_exige_periodo_livre_e_motivo(app):
    with app.app_context():
        r = criar_reserva(pessoa("ines.martins@ua.pt"), sala("A.1.12"), amanha(14), amanha(15), "Grupo")
        with pytest.raises(ErroReserva):      # cai no bloqueio 10–12
            alterar_pedido(r, amanha(10), amanha(11), "Teste")
        with pytest.raises(ErroReserva):      # sem motivo
            alterar_pedido(r, amanha(16), amanha(17), "")
        alterar_pedido(r, amanha(16), amanha(17), "Horário alternativo")
        assert r.inicio.hour == 16 and r.motivo_alteracao


def test_validacoes_basicas(app):
    with app.app_context():
        prof, s = pessoa("miguel.costa@ua.pt"), sala("B.2.10")
        with pytest.raises(ErroReserva):      # fim antes do início
            criar_reserva(prof, s, amanha(12), amanha(11), "x")
        with pytest.raises(ErroReserva):      # no passado
            criar_reserva(prof, s, datetime.now() - timedelta(days=1), datetime.now() - timedelta(hours=23), "x")
        with pytest.raises(ErroReserva):      # sem finalidade
            criar_reserva(prof, s, amanha(12), amanha(13), "  ")
        with pytest.raises(ErroReserva):      # admin não reserva
            criar_reserva(pessoa("sofia.almeida@ua.pt"), s, amanha(12), amanha(13), "x")
