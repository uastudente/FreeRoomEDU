"""Fluxos completos pela interface web (login, permissões, pedido, decisão)."""
from datetime import datetime, timedelta

from app.models import Notificacao, Reserva, Sala
from conftest import entrar

AMANHA = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


def test_login_invalido_e_valido(client):
    r = client.post("/login", data={"email": "ines.martins@ua.pt", "password": "errada"})
    assert b"incorretos" in r.data
    r = entrar(client, "ines.martins@ua.pt")
    assert b"Encontre a sala certa" in r.data


def test_paginas_exigem_login(client):
    for url in ("/salas/", "/reservas", "/admin/pedidos"):
        r = client.get(url)
        assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_estudante_nao_acede_ao_backoffice(client):
    entrar(client, "ines.martins@ua.pt")
    assert client.get("/admin/pedidos").status_code == 403


def test_disponibilidade_e_filtros(client):
    entrar(client, "ines.martins@ua.pt")
    r = client.get(f"/salas/?data={AMANHA}&inicio=10:00&fim=12:00")
    assert b"Ocupada" in r.data                       # A.1.12 está bloqueada
    r = client.get(f"/salas/?data={AMANHA}&inicio=10:00&fim=12:00&computadores=1&livres=1")
    assert b"B.2.10" not in r.data                    # sem PCs
    assert b"A.1.12" not in r.data                    # ocupada


def test_estudante_pede_e_admin_aprova(app, client):
    entrar(client, "ines.martins@ua.pt")
    with app.app_context():
        sid = Sala.query.filter_by(numero="B.2.10").first().id
    r = client.post(f"/salas/{sid}/reservar", follow_redirects=True,
                    data={"data": AMANHA, "inicio": "17:00", "fim": "18:00", "finalidade": "Grupo"})
    assert b"Pedido recebido" in r.data
    with app.app_context():
        rid = Reserva.query.filter_by(finalidade="Grupo").first().id

    with app.app_context():
        antes = Notificacao.query.filter(Notificacao.titulo.like("%aprovado%")).count()

    client.post("/logout")
    entrar(client, "sofia.almeida@ua.pt")
    r = client.get(f"/admin/pedidos/{rid}")
    assert r.status_code == 200 and b"Pedido sem conflito" in r.data
    r = client.post(f"/admin/pedidos/{rid}/aprovar", follow_redirects=True)
    assert b"Pedido aprovado" in r.data

    with app.app_context():
        assert db_estado(rid) == "confirmada"
        assert Notificacao.query.filter(Notificacao.titulo.like("%aprovado%")).count() == antes + 1


def db_estado(rid):
    from app import db
    return db.session.get(Reserva, rid).estado


def test_professor_reserva_direta(app, client):
    entrar(client, "miguel.costa@ua.pt")
    with app.app_context():
        sid = Sala.query.filter_by(numero="B.2.10").first().id
    r = client.post(f"/salas/{sid}/reservar", follow_redirects=True,
                    data={"data": AMANHA, "inicio": "17:00", "fim": "18:00", "finalidade": "Aula"})
    assert b"Reserva confirmada" in r.data
    # Segunda tentativa no mesmo período é recusada.
    r = client.post(f"/salas/{sid}/reservar", follow_redirects=True,
                    data={"data": AMANHA, "inicio": "17:30", "fim": "18:30", "finalidade": "Outra"})
    assert b"est\xc3\xa1 ocupada" in r.data


def test_admin_nao_reserva_e_api_disponibilidade(app, client):
    entrar(client, "sofia.almeida@ua.pt")
    with app.app_context():
        sid = Sala.query.filter_by(numero="A.1.12").first().id
    assert client.post(f"/salas/{sid}/reservar", data={}).status_code == 403
    j = client.get(f"/salas/{sid}/disponibilidade?data={AMANHA}&inicio=10:00&fim=11:00").get_json()
    assert j["ok"] is False and "aula" in j["mensagem"].lower()


def test_reserva_de_outro_utilizador_e_privada(app, client):
    with app.app_context():
        rid = Reserva.query.filter_by(finalidade="Estudo para exame").first().id
    entrar(client, "ines.martins@ua.pt")
    assert client.get(f"/reservas/{rid}").status_code == 403
