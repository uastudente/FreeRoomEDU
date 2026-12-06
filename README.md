# FreeRoom EDU

Sistema de reserva de salas de aula (Flask + SQLite) — projeto CTeSP ICO, Universidade de Aveiro.

## Como correr

Windows (PowerShell), na pasta do projeto:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app seed
flask --app app run --debug
```

Linux/macOS: igual, mas ativar com `source venv/bin/activate`.
Abrir http://127.0.0.1:5000. Testes: `pytest`.
Para recomeçar com dados limpos: `flask --app app seed --reset`.

## Contas de demonstração (palavra-passe `freeroom2026`)

| Perfil | Email |
|---|---|
| Estudante | ines.martins@ua.pt |
| Professor | miguel.costa@ua.pt |
| Administrador | sofia.almeida@ua.pt |

A base de dados fica em `instance/reservas.db` (abrir no DBeaver como SQLite).

## Estrutura

```
app/
├── __init__.py     fábrica da aplicação (config, extensões, blueprints)
├── models.py       tabelas: Utilizador, Sala, Reserva, Bloqueio, Notificacao
├── services.py     regras de negócio: conflitos, reservas, decisão de pedidos, notificações
├── auth.py         login/logout e @role_required (perfis)
├── salas.py        consultar salas, filtros, reservar, API de disponibilidade
├── reservas.py     as minhas reservas, detalhe, notificações
├── admin.py        backoffice: lista, análise, alterar/aprovar/rejeitar pedidos
├── routes.py       página inicial e privacidade
├── formatos.py     formatação de datas em português
├── seed.py         comando `flask seed` (dados de demonstração)
├── templates/      páginas HTML (Jinja2)
└── static/         css, js, imagem
tests/              pytest: regras de conflito e fluxos completos
```

## Requisitos cobertos

| Requisito | Onde |
|---|---|
| RF01 disponibilidade por data/hora | `salas.py` → `consultar` |
| RF02 login/logout | `auth.py` |
| RF03 perfis e permissões | `auth.role_required`, modelo `Utilizador.perfil` |
| RF04 reserva direta (professor) | `services.criar_reserva` |
| RF05 / RNF02 sem conflitos | `services.sobreposicao` (reservas confirmadas + bloqueios) |
| RF06 pedido do estudante (pendente) | `services.criar_reserva` |
| RF07 / RF08 ver, aprovar, rejeitar, alterar | `admin.py` + `services.aprovar_pedido/rejeitar_pedido/alterar_pedido` |
| RF09 detalhes e filtros de sala | `salas.py` (capacidade, projetor, computadores) |
| RF10 notificações | `services.notificar` (na plataforma + email se `MAIL_SERVER` definido) |
| RNF03 / RNF04 autenticação e controlo de acesso | `login_required`, `role_required` |
| RNF05 RGPD | palavras-passe com hash, dados mínimos, página de privacidade |
| RNF06 desempenho | consultas simples sobre SQLite |
| RNF08 integridade | chaves estrangeiras + verificação de conflito |
| RNF10 modularidade | blueprints + camada `services` |

Ficam para deploy (não são código da aplicação): **RNF07 HTTPS** (ex.: Caddy/Nginx à frente do Gunicorn)
e **RNF09 cópias de segurança** (copiar `instance/reservas.db` periodicamente).

## Email (opcional)

Sem configuração, os emails ficam apenas no log e as notificações aparecem no sino da aplicação.
Para enviar emails reais, definir as variáveis de ambiente `MAIL_SERVER`, `MAIL_PORT`,
`MAIL_USERNAME`, `MAIL_PASSWORD` e `MAIL_FROM`.

## Limitações conhecidas

- SQLite permite um escritor de cada vez; a verificação de conflitos é feita no código. Em produção com
  muitos utilizadores, usar PostgreSQL com uma restrição de exclusão.
- Não há ecrãs para criar/editar salas, bloqueios e utilizadores (fazem-se pelo `seed` ou diretamente na BD).
- A imagem do login foi recortada do mockup; substituir por uma foto em `app/static/img/campus.jpg`.
- Defina `SECRET_KEY` por variável de ambiente fora do desenvolvimento.
