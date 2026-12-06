"""Regras de negócio. As rotas só chamam estas funções (RNF10: modularidade).

Aqui vivem: deteção de conflitos (RF05/RNF02), criação de reservas (RF04/RF06),
decisão dos pedidos (RF08) e notificações (RF10).
"""
import smtplib
from collections import namedtuple
from datetime import datetime, timedelta
from email.message import EmailMessage

from flask import current_app

from . import db
from .formatos import data_curta, hora, intervalo
from .models import (ESTADO_CONFIRMADA, ESTADO_PENDENTE, ESTADO_REJEITADA,
                     PERFIL_ADMIN, PERFIL_PROFESSOR, Bloqueio, Notificacao,
                     Reserva, Utilizador)

Conflito = namedtuple("Conflito", "inicio fim motivo")

HORA_ABERTURA, HORA_FECHO = 8, 20  # janela mostrada na agenda do dia


class ErroReserva(Exception):
    """Erro de regra de negócio, com mensagem pronta a mostrar ao utilizador."""


# --------------------------------------------------------------- conflitos --
def sobreposicao(sala_id, inicio, fim, ignorar_reserva_id=None):
    """Devolve o primeiro Conflito (reserva confirmada ou bloqueio) que se
    sobreponha a [inicio, fim) na sala, ou None se o período estiver livre.

    Dois períodos sobrepõem-se se cada um começa antes de o outro acabar.
    """
    q = Reserva.query.filter(
        Reserva.sala_id == sala_id,
        Reserva.estado == ESTADO_CONFIRMADA,
        Reserva.inicio < fim,
        Reserva.fim > inicio,
    )
    if ignorar_reserva_id:
        q = q.filter(Reserva.id != ignorar_reserva_id)
    reserva = q.order_by(Reserva.inicio).first()
    if reserva:
        return Conflito(reserva.inicio, reserva.fim, "Reserva confirmada")

    bloqueio = (Bloqueio.query
                .filter(Bloqueio.sala_id == sala_id,
                        Bloqueio.inicio < fim, Bloqueio.fim > inicio)
                .order_by(Bloqueio.inicio).first())
    if bloqueio:
        return Conflito(bloqueio.inicio, bloqueio.fim, bloqueio.motivo)
    return None


def validar_periodo(inicio, fim):
    if fim <= inicio:
        raise ErroReserva("A hora de fim tem de ser posterior à hora de início.")
    if inicio.date() != fim.date():
        raise ErroReserva("A reserva tem de começar e acabar no mesmo dia.")
    if inicio < datetime.now():
        raise ErroReserva("Não é possível reservar um período que já começou.")


def agenda_dia(sala, dia, ignorar_reserva_id=None):
    """Lista de slots de 1h (08:00–20:00) com o estado de cada um (RF01)."""
    slots = []
    for h in range(HORA_ABERTURA, HORA_FECHO):
        ini = datetime(dia.year, dia.month, dia.day, h)
        fim = ini + timedelta(hours=1)
        c = sobreposicao(sala.id, ini, fim, ignorar_reserva_id)
        slots.append({"inicio": ini, "fim": fim, "conflito": c})
    return slots


# ---------------------------------------------------------------- reservas --
def criar_reserva(utilizador, sala, inicio, fim, finalidade):
    """Professor: reserva confirmada de imediato (RF04).
    Estudante: pedido pendente de validação (RF06)."""
    if utilizador.perfil == PERFIL_ADMIN:
        raise ErroReserva("Os administradores não efetuam reservas.")
    finalidade = (finalidade or "").strip()
    if not finalidade:
        raise ErroReserva("Indique a finalidade da reserva.")
    validar_periodo(inicio, fim)

    c = sobreposicao(sala.id, inicio, fim)
    if c:
        raise ErroReserva(
            f"A sala {sala.numero} está ocupada entre {intervalo(c.inicio, c.fim)} "
            f"({c.motivo.lower()}). Escolha outro período.")

    direta = utilizador.perfil == PERFIL_PROFESSOR
    reserva = Reserva(
        utilizador=utilizador, sala=sala, inicio=inicio, fim=fim,
        finalidade=finalidade,
        estado=ESTADO_CONFIRMADA if direta else ESTADO_PENDENTE)
    db.session.add(reserva)
    db.session.flush()  # atribui o id (necessário para a referência)

    if direta:
        notificar(utilizador, f"Reserva {reserva.referencia} confirmada",
                  f"A sala {sala.numero} está reservada em {data_curta(inicio)}, "
                  f"{intervalo(inicio, fim)}.", reserva)
    else:
        notificar(utilizador, f"Pedido {reserva.referencia} recebido",
                  f"Recebemos o seu pedido para a sala {sala.numero} em "
                  f"{data_curta(inicio)}, {intervalo(inicio, fim)}. O pedido "
                  "mantém-se pendente até à decisão da administração.", reserva)
    db.session.commit()
    return reserva


def _exigir_pendente(reserva):
    if reserva.estado != ESTADO_PENDENTE:
        raise ErroReserva("Este pedido já foi decidido.")


def aprovar_pedido(reserva):
    """RF08: aprovar. Volta a verificar o conflito (RF05)."""
    _exigir_pendente(reserva)
    validar_periodo(reserva.inicio, reserva.fim)
    c = sobreposicao(reserva.sala_id, reserva.inicio, reserva.fim, reserva.id)
    if c:
        raise ErroReserva(
            f"Não é possível aprovar: existe uma sobreposição em "
            f"{intervalo(c.inicio, c.fim)} ({c.motivo.lower()}).")
    reserva.estado = ESTADO_CONFIRMADA
    notificar(reserva.utilizador, f"Pedido {reserva.referencia} aprovado",
              f"O seu pedido para a sala {reserva.sala.numero} em "
              f"{data_curta(reserva.inicio)}, {intervalo(reserva.inicio, reserva.fim)} "
              "foi aprovado.", reserva)
    db.session.commit()


def rejeitar_pedido(reserva):
    _exigir_pendente(reserva)
    reserva.estado = ESTADO_REJEITADA
    notificar(reserva.utilizador, f"Pedido {reserva.referencia} rejeitado",
              f"O seu pedido para a sala {reserva.sala.numero} em "
              f"{data_curta(reserva.inicio)}, {intervalo(reserva.inicio, reserva.fim)} "
              "não foi aprovado.", reserva)
    db.session.commit()


def alterar_pedido(reserva, inicio, fim, motivo):
    """RF08: o administrador propõe outro período livre e regista o motivo."""
    _exigir_pendente(reserva)
    motivo = (motivo or "").strip()
    if not motivo:
        raise ErroReserva("Indique o motivo da alteração.")
    validar_periodo(inicio, fim)
    c = sobreposicao(reserva.sala_id, inicio, fim, reserva.id)
    if c:
        raise ErroReserva(
            f"O período proposto sobrepõe-se a {intervalo(c.inicio, c.fim)} "
            f"({c.motivo.lower()}).")
    reserva.inicio, reserva.fim, reserva.motivo_alteracao = inicio, fim, motivo
    notificar(reserva.utilizador, f"Pedido {reserva.referencia} alterado",
              f"O período do seu pedido foi alterado para {data_curta(inicio)}, "
              f"{intervalo(inicio, fim)}. Motivo: {motivo}", reserva)
    db.session.commit()


# ------------------------------------------------------------ notificações --
def notificar(utilizador, titulo, mensagem, reserva=None):
    """Guarda a notificação na plataforma e tenta enviar email (RF10).
    Falhas no email nunca impedem a operação principal."""
    db.session.add(Notificacao(utilizador=utilizador, reserva_id=reserva.id if reserva else None,
                               titulo=titulo, mensagem=mensagem))
    _enviar_email(utilizador.email, titulo, mensagem)


def _enviar_email(destino, assunto, corpo):
    cfg = current_app.config
    if not cfg.get("MAIL_SERVER"):
        current_app.logger.info("[email simulado] para=%s assunto=%s", destino, assunto)
        return
    try:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = cfg["MAIL_FROM"], destino, f"FreeRoom EDU · {assunto}"
        msg.set_content(corpo)
        with smtplib.SMTP(cfg["MAIL_SERVER"], cfg["MAIL_PORT"], timeout=10) as s:
            s.starttls()
            if cfg.get("MAIL_USERNAME"):
                s.login(cfg["MAIL_USERNAME"], cfg["MAIL_PASSWORD"])
            s.send_message(msg)
    except Exception:  # noqa: BLE001
        current_app.logger.exception("Falha ao enviar email para %s", destino)
