"""Modelos = tabelas da base de dados (ver o diagrama ER do relatório)."""
from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from . import db, login_manager

PERFIL_ESTUDANTE = "estudante"
PERFIL_PROFESSOR = "professor"
PERFIL_ADMIN = "admin"

ESTADO_PENDENTE = "pendente"
ESTADO_CONFIRMADA = "confirmada"
ESTADO_REJEITADA = "rejeitada"


class Utilizador(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    # O email institucional é o "login" (como no mockup).
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    perfil = db.Column(db.String(20), nullable=False)

    reservas = db.relationship("Reserva", back_populates="utilizador")
    notificacoes = db.relationship("Notificacao", back_populates="utilizador")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def iniciais(self):
        partes = self.nome.split()
        return (partes[0][0] + partes[-1][0]).upper() if len(partes) > 1 else partes[0][:2].upper()

    @property
    def perfil_nome(self):
        return {"estudante": "Estudante", "professor": "Professor",
                "admin": "Administrador"}[self.perfil]

    @property
    def e_admin(self):
        return self.perfil == PERFIL_ADMIN


class Sala(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)  # ex.: "A.1.12"
    edificio = db.Column(db.String(80), nullable=False)
    piso = db.Column(db.Integer, nullable=False)
    capacidade = db.Column(db.Integer, nullable=False)
    projetor = db.Column(db.Boolean, nullable=False, default=False)
    computadores = db.Column(db.Integer, nullable=False, default=0)  # 0 = sem PCs

    reservas = db.relationship("Reserva", back_populates="sala")
    bloqueios = db.relationship("Bloqueio", back_populates="sala")

    @property
    def localizacao(self):
        return f"{self.edificio} · Piso {self.piso}"

    @property
    def equipamento(self):
        itens = []
        if self.projetor:
            itens.append("Projetor")
        if self.computadores:
            itens.append(f"{self.computadores} computadores")
        return itens


class Reserva(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    utilizador_id = db.Column(db.Integer, db.ForeignKey("utilizador.id"), nullable=False)
    sala_id = db.Column(db.Integer, db.ForeignKey("sala.id"), nullable=False)
    inicio = db.Column(db.DateTime, nullable=False)
    fim = db.Column(db.DateTime, nullable=False)
    finalidade = db.Column(db.String(200), nullable=False, default="")
    estado = db.Column(db.String(20), nullable=False, default=ESTADO_PENDENTE)
    criada_em = db.Column(db.DateTime, nullable=False, default=datetime.now)
    # Preenchido quando o administrador altera o período de um pedido (RF08).
    motivo_alteracao = db.Column(db.String(300))

    utilizador = db.relationship("Utilizador", back_populates="reservas")
    sala = db.relationship("Sala", back_populates="reservas")

    @property
    def referencia(self):
        return f"FR-{self.criada_em.year}-{self.id:04d}"

    @property
    def duracao_minutos(self):
        return int((self.fim - self.inicio).total_seconds() // 60)


class Bloqueio(db.Model):
    """Torna uma sala indisponível (aula fixa, manutenção, ...)."""
    id = db.Column(db.Integer, primary_key=True)
    sala_id = db.Column(db.Integer, db.ForeignKey("sala.id"), nullable=False)
    motivo = db.Column(db.String(120), nullable=False)
    inicio = db.Column(db.DateTime, nullable=False)
    fim = db.Column(db.DateTime, nullable=False)

    sala = db.relationship("Sala", back_populates="bloqueios")


class Notificacao(db.Model):
    """Notificação na plataforma (RF10); também é enviada por email."""
    id = db.Column(db.Integer, primary_key=True)
    utilizador_id = db.Column(db.Integer, db.ForeignKey("utilizador.id"), nullable=False)
    reserva_id = db.Column(db.Integer, db.ForeignKey("reserva.id"))
    titulo = db.Column(db.String(150), nullable=False)
    mensagem = db.Column(db.String(400), nullable=False)
    criada_em = db.Column(db.DateTime, nullable=False, default=datetime.now)
    lida = db.Column(db.Boolean, nullable=False, default=False)

    utilizador = db.relationship("Utilizador", back_populates="notificacoes")


@login_manager.user_loader
def carregar_utilizador(user_id):
    return db.session.get(Utilizador, int(user_id))
