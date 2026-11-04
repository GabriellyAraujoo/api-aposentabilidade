FROM python:3.11-slim

# Imagem da API. O container roda a aplicacao com Gunicorn, que e o servidor
# adequado para producao (o `flask run` fica so para desenvolvimento).
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY dados ./dados
COPY run.py .

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "run:app"]
