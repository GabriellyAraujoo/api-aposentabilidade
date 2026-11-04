"""
Fabrica da aplicacao Flask.

Separar a criacao da aplicacao da execucao (`main`) permite que os testes
importem `create_app` e montem uma aplicacao isolada, sem subir servidor.
"""

import os

from flask import Flask, jsonify

from .rotas import bp
from .servico import ServicoAposentabilidade


def create_app(config=None):
    """Cria e configura a aplicacao.

    Args:
        config (dict): Opcois de configuracao, como o caminho dos dados e a
            data de referencia. Se nao for informada, usa os valores padrao.

    Returns:
        flask.Flask: Aplicacao pronta para rodar ou testar.
    """
    app = Flask(__name__)

    pasta_base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    opcoes = {
        'CAMINHO_DADOS': os.path.join(pasta_base, 'dados', 'servidores.csv'),
        'DATA_REFERENCIA': '2026-11-03',
        'JSON_SORT_KEYS': False,
        'TESTING': False,
    }
    if config:
        opcoes.update(config)

    app.config.update(opcoes)

    servico = ServicoAposentabilidade(
        opcoes['CAMINHO_DADOS'], opcoes['DATA_REFERENCIA']
    )
    app.extensions['servico'] = servico

    app.register_blueprint(bp)

    @app.errorhandler(404)
    def nao_encontrado(erro):
        """Devolve JSON, e nao HTML, quando a rota nao existe."""
        return jsonify({'erro': 'recurso nao encontrado'}), 404

    @app.errorhandler(500)
    def erro_interno(erro):
        """Devolve JSON no formato da API quando o servidor falha."""
        return jsonify({'erro': 'erro interno do servidor'}), 500

    return app
