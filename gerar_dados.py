"""
Gerador do conjunto de dados sintetico.

O estudo de caso original usava a base real da PGFN, com dados pessoais
identificaveis de servidores. Publicar isso seria expor informacao de
terceiros, entao aqui os nomes e as datas sao inventados, mantendo o mesmo
esquema de colunas.

O gerador e deterministico: usa semente fixa, entao rodar de novo produz
exatamente o mesmo arquivo. Isso importa para os testes, que dependem dos
mesmos numeros.

Como executar:
    python gerar_dados.py
"""

import csv
import os
import random
from datetime import date, timedelta

# Semente fixa: garante que o arquivo gerado seja sempre o mesmo.
SEMENTE = 20261103

NUMERO_SERVIDORES = 300

# Nomes ficticios, montados a partir de uma lista pequena de prenomes e
# sobrenomes. Nao correspondem a pessoas reais.
PRENOMES_F = [
    'Ana', 'Beatriz', 'Camila', 'Daniela', 'Eduarda', 'Fernanda', 'Gabriela',
    'Helena', 'Isabela', 'Juliana', 'Karina', 'Larissa', 'Mariana', 'Natalia',
    'Olivia', 'Patricia', 'Renata', 'Sabrina', 'Tatiana', 'Vanessa',
]
PRENOMES_M = [
    'Andre', 'Bruno', 'Carlos', 'Daniel', 'Eduardo', 'Fabio', 'Gustavo',
    'Henrique', 'Igor', 'Joao', 'Leandro', 'Marcelo', 'Nicolas', 'Otavio',
    'Paulo', 'Rafael', 'Sergio', 'Thiago', 'Vinicius', 'Wesley',
]
SOBRENOMES = [
    'Almeida', 'Barbosa', 'Cardoso', 'Duarte', 'Esteves', 'Ferreira',
    'Gomes', 'Henriques', 'Inacio', 'Jesus', 'Klein', 'Lima', 'Machado',
    'Nunes', 'Oliveira', 'Pereira', 'Queiroz', 'Ribeiro', 'Santos',
    'Teixeira', 'Vieira',
]
ORGAOS = [
    'Ministerio da Fazenda',
    'Ministerio da Gestao',
    'Secretaria-Geral da Presidencia',
    'Instituto de Pesquisas',
    'Departamento de Tecnologia',
]

# Faixas de tempo de servico, em anos, sorteadas para cada servidor.
FAIXAS_SERVICO = [5, 10, 15, 20, 25, 30, 35, 38]


def _data_aleatoria(aleatorio, data_inicial, data_final):
    """Sorteia uma data entre duas datas, inclusive.

    Args:
        aleatorio (random.Random): Gerador aleatorio ja semeado.
        data_inicial (datetime.date): Data inicial do intervalo.
        data_final (datetime.date): Data final do intervalo.

    Returns:
        datetime.date: Data sorteada.
    """
    dias = (data_final - data_inicial).days
    return data_inicial + timedelta(days=aleatorio.randint(0, dias))


def gerar_registros(numero=NUMERO_SERVIDORES, semente=SEMENTE):
    """Gera a lista de servidores sinteticos.

    Args:
        numero (int): Quantidade de servidores a gerar.
        semente (int): Semente do gerador aleatorio.

    Returns:
        list[dict]: Um dicionario por servidor, com as colunas do esquema.
    """
    aleatorio = random.Random(semente)
    registros = []

    for indice in range(1, numero + 1):
        sexo = 'F' if aleatorio.random() < 0.5 else 'M'
        prenomes = PRENOMES_F if sexo == 'F' else PRENOMES_M

        # Nascimento entre 1950 e 2005.
        nascimento = _data_aleatoria(
            aleatorio, date(1950, 1, 1), date(2005, 12, 31)
        )

        # Tempo de servico: entre 5 e 38 anos, medido a partir do nascimento.
        tempo_servico = aleatorio.choice(FAIXAS_SERVICO)
        ingresso = nascimento + timedelta(days=int(tempo_servico * 365.25))

        # O ingresso nao pode passar de 2026, senao o tempo de servico
        # viraria negativo na data de referencia.
        limite = date(2026, 1, 1)
        if ingresso > limite:
            ingresso = limite

        registros.append({
            'id': indice,
            'nome': '{0} {1} {2}'.format(
                aleatorio.choice(prenomes),
                aleatorio.choice(SOBRENOMES),
                aleatorio.choice(SOBRENOMES),
            ),
            'codsexo': sexo,
            'datanascimento': nascimento.isoformat(),
            'dataocorringressoorgao': ingresso.isoformat(),
            'orgao': aleatorio.choice(ORGAOS),
        })

    return registros


def main():
    """Grava o arquivo CSV com os dados sinteticos."""
    registros = gerar_registros()
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dados')
    os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, 'servidores.csv')

    colunas = [
        'id', 'nome', 'codsexo', 'datanascimento',
        'dataocorringressoorgao', 'orgao',
    ]
    with open(caminho, 'w', newline='', encoding='utf-8') as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(registros)

    print('Gravado {0} registros em {1}'.format(len(registros), caminho))


if __name__ == '__main__':
    main()
