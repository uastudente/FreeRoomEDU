"""Comando para preencher a base de dados com dados de exemplo.

Uso:  flask --app app seed
(Como não há página de registo, é assim que se criam as primeiras contas.)
"""
import click
from flask.cli import with_appcontext

from . import db
from .models import (PERFIL_ADMIN, PERFIL_ESTUDANTE, PERFIL_PROFESSOR, Sala,
                     Utilizador)

UTILIZADORES = [
    ("Administrador", "admin", "admin123", PERFIL_ADMIN),
    ("Professor Exemplo", "professor", "prof123", PERFIL_PROFESSOR),
    ("Estudante Exemplo", "estudante", "aluno123", PERFIL_ESTUDANTE),
]

SALAS = [("4.2.15", 30), ("4.2.16", 30), ("4.3.01", 60), ("LAB-1", 20)]


@click.command("seed")
@with_appcontext
def seed_command():
    """Cria utilizadores e salas de exemplo (não duplica se já existirem)."""
    for nome, login, password, perfil in UTILIZADORES:
        if not Utilizador.query.filter_by(login=login).first():
            u = Utilizador(nome=nome, login=login, perfil=perfil)
            u.set_password(password)
            db.session.add(u)

    for numero, capacidade in SALAS:
        if not Sala.query.filter_by(numero=numero).first():
            db.session.add(Sala(numero=numero, capacidade=capacidade))

    db.session.commit()
    click.echo("Base de dados preenchida.")
