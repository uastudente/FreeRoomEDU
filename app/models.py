"""Modelos = as tabelas da base de dados, escritas como classes Python.

Cada classe é uma tabela; cada db.Column é uma coluna; cada instância da
classe é uma linha. O SQLAlchemy traduz isto para SQL por nós.
"""
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db, login_manager

# Valores permitidos (usados como "constantes" para evitar erros de escrita).
PERFIL_ESTUDANTE = "estudante"
PERFIL_PROFESSOR = "professor"
PERFIL_ADMIN = "admin"

ESTADO_PENDENTE = "pendente"
ESTADO_CONFIRMADA = "confirmada"
ESTADO_REJEITADA = "rejeitada"


class Utilizador(UserMixin, db.Model):
    # UserMixin dá ao modelo os métodos que o Flask-Login precisa
    # (is_authenticated, get_id, ...).
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    login = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    perfil = db.Column(db.String(20), nullable=False)  # estudante|professor|admin

    # Uma lista com todas as reservas deste utilizador (relação 1:N).
    reservas = db.relationship("Reserva", back_populates="utilizador")

    def set_password(self, password):
        # Guardamos apenas o hash, nunca a password em texto simples (RNF05).
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Sala(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)  # ex.: "4.2.15"
    capacidade = db.Column(db.Integer, nullable=False)

    reservas = db.relationship("Reserva", back_populates="sala")


class Reserva(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Chaves estrangeiras: ligam cada reserva a um utilizador e a uma sala.
    utilizador_id = db.Column(db.Integer, db.ForeignKey("utilizador.id"), nullable=False)
    sala_id = db.Column(db.Integer, db.ForeignKey("sala.id"), nullable=False)
    inicio = db.Column(db.DateTime, nullable=False)
    fim = db.Column(db.DateTime, nullable=False)
    estado = db.Column(db.String(20), nullable=False, default=ESTADO_PENDENTE)

    utilizador = db.relationship("Utilizador", back_populates="reservas")
    sala = db.relationship("Sala", back_populates="reservas")


@login_manager.user_loader
def carregar_utilizador(user_id):
    """O Flask-Login chama isto em cada pedido para saber quem está autenticado,
    a partir do id guardado na sessão."""
    return db.session.get(Utilizador, int(user_id))
