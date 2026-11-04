"""
Rotas HTTP da API.

Cada rota valida a entrada, chama o servico e devolve JSON. As rotas nao
contem regra de negocio: quem decide sobre elegibilidade e o modulo de regras.
"""

from flask import Blueprint, current_app, jsonify, request

from .regras import DadosInvalidos
from .servico import ServidorNaoEncontrado

bp = Blueprint('api', __name__, url_prefix='/api')


def _servico():
    """Pega a instancia do servico registrada na aplicacao.

    Returns:
        ServicoAposentabilidade: Servico com os dados carregados.
    """
    return current_app.extensions['servico']


def _erro(mensagem, codigo=400):
    """Monta a resposta de erro no formato unico da API.

    Args:
        mensagem (str): Texto que explica o que deu errado.
        codigo (int): Codigo HTTP de status.

    Returns:
        tuple: Corpo JSON e codigo HTTP.
    """
    return jsonify({'erro': mensagem}), codigo


@bp.get('/saude')
def saude():
    """Verifica se a API esta de pe.

    Returns:
        Response: Estado da API e o total de servidores carregados.
    """
    servico = _servico()
    return jsonify({
        'status': 'ok',
        'total_servidores': len(servico.df),
    })


@bp.get('/servidores')
def listar_servidores():
    """Lista servidores, com filtros por sexo e por elegibilidade.

    Query params:
        sexo (str): 'F' ou 'M'.
        apto (str): 'true' ou 'false', para filtrar por elegibilidade.
        limite (int): Numero maximo de registros. Padrao 50.
        deslocamento (int): Quantos registros pular. Padrao 0.

    Returns:
        Response: Lista paginada de servidores.
    """
    sexo = request.args.get('sexo')
    if sexo and sexo not in ('F', 'M'):
        return _erro("parametro 'sexo' invalido: use 'F' ou 'M'")

    apto = request.args.get('apto')
    if apto is not None and apto.lower() not in ('true', 'false'):
        return _erro("parametro 'apto' invalido: use 'true' ou 'false'")

    try:
        limite = int(request.args.get('limite', 50))
        deslocamento = int(request.args.get('deslocamento', 0))
    except ValueError:
        return _erro("parametros 'limite' e 'deslocamento' devem ser numeros inteiros")

    if limite < 1 or limite > 200:
        return _erro("parametro 'limite' deve estar entre 1 e 200")
    if deslocamento < 0:
        return _erro("parametro 'deslocamento' nao pode ser negativo")

    resultado = _servico().listar_servidores(
        sexo=sexo,
        somente_aptos=(apto is not None and apto.lower() == 'true'),
        limite=limite,
        deslocamento=deslocamento,
    )
    return jsonify(resultado)


@bp.get('/servidores/<int:identificador>')
def obter_servidor(identificador):
    """Devolve um servidor pelo id, ja com o resultado da regra.

    Args:
        identificador (int): Id do servidor.

    Returns:
        Response: Dados do servidor, ou 404 se o id nao existir.
    """
    try:
        servidor = _servico().obter_servidor(identificador)
    except ServidorNaoEncontrado as erro:
        return _erro(str(erro), 404)
    return jsonify(servidor)


@bp.get('/resumo')
def resumo():
    """Devolve os indicadores agregados do conjunto de servidores.

    Returns:
        Response: Totais por situacao e por sexo.
    """
    return jsonify(_servico().resumo())


@bp.post('/avaliar')
def avaliar_servidor():
    """Avalia a elegibilidade de um servidor enviado no corpo da requisicao.

    Corpo esperado:
        {
            "codsexo": "F",
            "datanascimento": "1960-05-12",
            "dataocorringressoorgao": "1985-03-01"
        }

    Returns:
        Response: Resultado da regra, ou 400 se a entrada for invalida.
    """
    corpo = request.get_json(silent=True)
    if corpo is None:
        return _erro('corpo da requisicao precisa ser JSON valido')

    obrigatorios = ['codsexo', 'datanascimento', 'dataocorringressoorgao']
    faltando = [campo for campo in obrigatorios if campo not in corpo]
    if faltando:
        return _erro('campos obrigatorios ausentes: {0}'.format(', '.join(faltando)))

    try:
        nascimento = _para_data(corpo['datanascimento'])
        ingresso = _para_data(corpo['dataocorringressoorgao'])
    except ValueError:
        return _erro("datas devem estar no formato 'AAAA-MM-DD'")

    try:
        resultado = _servico().avaliar(
            corpo['codsexo'], nascimento, ingresso
        )
    except DadosInvalidos as erro:
        return _erro(str(erro))

    return jsonify(resultado), 201


def _para_data(texto):
    """Converte um texto 'AAAA-MM-DD' em date.

    Args:
        texto (str): Data no formato ISO.

    Returns:
        datetime.date: Data convertida.

    Raises:
        ValueError: Se o texto nao estiver no formato esperado.
    """
    from datetime import datetime

    return datetime.strptime(texto, '%Y-%m-%d').date()
