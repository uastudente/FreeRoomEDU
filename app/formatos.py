"""Funções auxiliares de formatação e leitura de datas/horas (em português)."""
from datetime import date, datetime

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
MESES_CURTOS = ["jan.", "fev.", "mar.", "abr.", "mai.", "jun.", "jul.", "ago.",
                "set.", "out.", "nov.", "dez."]
DIAS = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
        "Sexta-feira", "Sábado", "Domingo"]


def hora(dt):
    return dt.strftime("%H:%M")


def intervalo(inicio, fim):
    return f"{hora(inicio)}–{hora(fim)}"


def data_curta(dt):  # 20 out. 2026
    return f"{dt.day} {MESES_CURTOS[dt.month - 1]} {dt.year}"


def data_curta_sem_ano(dt):  # 20 out.
    return f"{dt.day} {MESES_CURTOS[dt.month - 1]}"


def data_longa(dt):  # 20 de outubro de 2026
    return f"{dt.day} de {MESES[dt.month - 1]} de {dt.year}"


def dia_semana_data(dt):  # Terça-feira, 20 de outubro
    return f"{DIAS[dt.weekday()]}, {dt.day} de {MESES[dt.month - 1]}"


def duracao(minutos):
    h, m = divmod(int(minutos), 60)
    if h and m:
        return f"{h}h{m:02d}"
    if h:
        return f"{h} hora" + ("s" if h > 1 else "")
    return f"{m} min"


def data_hora_curta(dt):  # 19 out. 2026 · 11:42
    return f"{data_curta(dt)} · {hora(dt)}"


def ler_data(texto):
    """'2026-10-20' -> date. Levanta ValueError se for inválida."""
    return datetime.strptime(texto, "%Y-%m-%d").date()


def ler_hora(texto):
    return datetime.strptime(texto, "%H:%M").time()


def ler_periodo(data_txt, inicio_txt, fim_txt):
    """Junta data + horas e devolve (inicio, fim) como datetime."""
    dia = ler_data(data_txt)
    return (datetime.combine(dia, ler_hora(inicio_txt)),
            datetime.combine(dia, ler_hora(fim_txt)))


def registar_filtros(app):
    for f in (hora, intervalo, data_curta, data_curta_sem_ano, data_longa,
              dia_semana_data, duracao, data_hora_curta):
        app.jinja_env.filters[f.__name__] = f
    app.jinja_env.globals["hoje"] = date.today
