"""
Ponto de entrada da API.

Sobe o servidor de desenvolvimento. Em producao, o mesmo objeto `app` seria
servido por um servidor WSGI, como o Gunicorn.

Como executar:
    pip install -r requirements.txt
    python gerar_dados.py      # cria o conjunto de dados sintetico
    python run.py              # sobe em http://127.0.0.1:5000
"""

from app import create_app

app = create_app()


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
