# Free Room EDU

Sistema de reserva de salas (Flask + SQLite).

## Como correr

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

flask --app app seed            # cria utilizadores e salas de exemplo
flask --app app run --debug     # http://127.0.0.1:5000
pytest                          # corre os testes
```

Contas de exemplo: `admin/admin123`, `professor/prof123`, `estudante/aluno123`.
