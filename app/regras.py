"""
Regras de negocio: elegibilidade a aposentadoria.

Este modulo nao importa Flask nem Pandas de proposito: e a camada de dominio,
e precisa poder ser testada sozinha, sem servidor e sem banco de dados.

A regra vem do estudo de caso da PGFN:

    Feminino: mais de 60 anos de idade e mais de 10 anos de tempo de servico
    Masculino: mais de 65 anos de idade e mais de 15 anos de tempo de servico

O "> " e estrito de proposito. Quem tem exatamente 60 anos e exatamente 10 anos
de servico ainda nao cumpre "mais de 60 anos e mais de 10 anos".
"""

from datetime import date

# ---------------------------------------------------------------------------
# Parametros da regra, por sexo
# ---------------------------------------------------------------------------
REGRAS = {
    'F': {'idade_minima': 60, 'servico_minimo': 10},
    'M': {'idade_minima': 65, 'servico_minimo': 15},
}

# Rotulo legivel de cada sexo, usado nas respostas da API.
DESCRICAO_SEXO = {
    'F': 'Feminino',
    'M': 'Masculino',
}


class DadosInvalidos(ValueError):
    """Levantada quando a entrada nao permite aplicar a regra."""


def idade_em_anos(nascimento, referencia):
    """Calcula a idade em anos completos na data de referencia.

    Args:
        nascimento (datetime.date): Data de nascimento.
        referencia (datetime.date): Data usada como "hoje".

    Returns:
        int: Idade em anos completos.
    """
    anos = referencia.year - nascimento.year
    if (referencia.month, referencia.day) < (nascimento.month, nascimento.day):
        anos -= 1
    return anos


def tempo_de_servico_em_anos(ingresso, referencia):
    """Calcula o tempo de servico em anos completos na data de referencia.

    Args:
        ingresso (datetime.date): Data de ingresso no orgao.
        referencia (datetime.date): Data usada como "hoje".

    Returns:
        int: Tempo de servico em anos completos.
    """
    anos = referencia.year - ingresso.year
    if (referencia.month, referencia.day) < (ingresso.month, ingresso.day):
        anos -= 1
    return anos


def avaliar(codsexo, nascimento, ingresso, referencia):
    """Aplica a regra de elegibilidade a um servidor.

    Args:
        codsexo (str): 'F' ou 'M'.
        nascimento (datetime.date): Data de nascimento.
        ingresso (datetime.date): Data de ingresso no orgao.
        referencia (datetime.date): Data usada como "hoje".

    Returns:
        dict: Idade, tempo de servico, se esta apto, a regra aplicada e a
            lista de motivos que impediram a elegibilidade.

    Raises:
        DadosInvalidos: Se o sexo nao existe na regra, se as datas nao sao
            validas ou se a data de ingresso for anterior ao nascimento.
    """
    if codsexo not in REGRAS:
        raise DadosInvalidos(
            "codsexo invalido: use 'F' ou 'M', recebido '{0}'".format(codsexo)
        )
    if not isinstance(nascimento, date) or not isinstance(ingresso, date):
        raise DadosInvalidos('datas de nascimento e ingresso sao obrigatorias')
    if ingresso < nascimento:
        raise DadosInvalidos('data de ingresso anterior ao nascimento')

    regra = REGRAS[codsexo]
    idade = idade_em_anos(nascimento, referencia)
    tempo_servico = tempo_de_servico_em_anos(ingresso, referencia)

    motivos = []
    if idade <= regra['idade_minima']:
        motivos.append(
            'idade {0} nao e maior que {1} anos'.format(idade, regra['idade_minima'])
        )
    if tempo_servico <= regra['servico_minimo']:
        motivos.append(
            'tempo de servico {0} nao e maior que {1} anos'.format(
                tempo_servico, regra['servico_minimo']
            )
        )

    return {
        'codsexo': codsexo,
        'sexo': DESCRICAO_SEXO[codsexo],
        'idade': idade,
        'tempo_servico': tempo_servico,
        'aposentavel': not motivos,
        'regra': {
            'idade_minima': regra['idade_minima'],
            'servico_minimo': regra['servico_minimo'],
        },
        'motivos': motivos,
    }
