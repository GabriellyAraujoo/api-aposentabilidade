"""
Testes da camada de servico e das rotas HTTP.

Os testes de rota usam o cliente de teste do Flask, que sobe a aplicacao em
memoria. Nao e preciso rodar servidor nem fazer requisicao de rede.
"""

import os

import pytest

from app import create_app
from app.servico import ServicoAposentabilidade, ServidorNaoEncontrado

PASTA_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMINHO_DADOS = os.path.join(PASTA_BASE, 'dados', 'servidores.csv')


@pytest.fixture
def servico():
    """Servico com o conjunto de dados sintetico carregado."""
    return ServicoAposentabilidade(CAMINHO_DADOS, '2026-11-03')


@pytest.fixture
def cliente():
    """Cliente HTTP de teste, com a aplicacao configurada."""
    aplicacao = create_app({
        'CAMINHO_DADOS': CAMINHO_DADOS,
        'DATA_REFERENCIA': '2026-11-03',
        'TESTING': True,
    })
    with aplicacao.test_client() as cliente:
        yield cliente


class TestClassificar:
    """Testes da classificacao do conjunto inteiro."""

    def test_classificar_devolve_as_colunas_esperadas(self, servico):
        """O relatorio tem as seis colunas da regra."""
        relatorio = servico.classificar()
        assert list(relatorio.columns) == [
            'id', 'nome', 'codsexo', 'idade', 'tempo_servico', 'aposentavel'
        ]

    def test_classificar_nao_altera_o_dataframe_original(self, servico):
        """Classificar duas vezes nao muda o resultado: a copia protege o original."""
        primeiro = servico.classificar()
        segundo = servico.classificar()
        assert primeiro['aposentavel'].tolist() == segundo['aposentavel'].tolist()
        assert 'aposentavel' not in servico.df.columns

    def test_tem_servidores_elegiveis(self, servico):
        """O conjunto sintetico produz elegiveis, senao o relatorio seria vazio."""
        relatorio = servico.classificar()
        assert relatorio['aposentavel'].sum() > 0


class TestObterServidor:
    """Testes da busca por id."""

    def test_encontra_servidor_existente(self, servico):
        """Um id valido devolve o servidor com a regra aplicada."""
        servidor = servico.obter_servidor(1)
        assert servidor['id'] == 1
        assert servidor['codsexo'] in ('F', 'M')
        assert 'aposentavel' in servidor

    def test_id_inexistente_levanta_erro(self, servico):
        """Id que nao existe vira erro de servico."""
        with pytest.raises(ServidorNaoEncontrado):
            servico.obter_servidor(99999)


class TestListar:
    """Testes da listagem com filtros e paginacao."""

    def test_limite_respeita_o_pedido(self, servico):
        """A paginacao devolve no maximo o numero de itens pedido."""
        resultado = servico.listar_servidores(limite=10)
        assert len(resultado['itens']) == 10
        assert resultado['total'] > 10

    def test_deslocamento_pula_itens(self, servico):
        """O deslocamento comeca a listagem a partir do item indicado."""
        primeira = servico.listar_servidores(limite=5, deslocamento=0)
        segunda = servico.listar_servidores(limite=5, deslocamento=5)
        assert primeira['itens'][0]['id'] != segunda['itens'][0]['id']

    def test_filtro_por_sexo(self, servico):
        """Filtrar por sexo devolve so servidores daquele sexo."""
        resultado = servico.listar_servidores(sexo='F', limite=100)
        assert all(item['codsexo'] == 'F' for item in resultado['itens'])

    def test_filtro_somente_aptos(self, servico):
        """Filtrar por aptos devolve so quem cumpre a regra."""
        resultado = servico.listar_servidores(somente_aptos=True, limite=100)
        assert all(item['aposentavel'] for item in resultado['itens'])


class TestResumo:
    """Testes dos indicadores agregados."""

    def test_resumo_tem_total_e_percentual(self, servico):
        """O resumo traz o total e o percentual de elegiveis."""
        resumo = servico.resumo()
        assert resumo['total_servidores'] > 0
        assert 0 <= resumo['percentual_elegiveis'] <= 100

    def test_percentual_bate_com_o_total(self, servico):
        """O percentual e coerente com as contagens."""
        resumo = servico.resumo()
        esperado = round(
            resumo['total_elegiveis'] / resumo['total_servidores'] * 100, 2
        )
        assert resumo['percentual_elegiveis'] == esperado


class TestRotas:
    """Testes das rotas HTTP."""

    def test_saude_responde_ok(self, cliente):
        """A rota de saude responde 200 com o total de servidores."""
        resposta = cliente.get('/api/saude')
        assert resposta.status_code == 200
        assert resposta.json['status'] == 'ok'
        assert resposta.json['total_servidores'] > 0

    def test_listar_servidores_devolve_pagina(self, cliente):
        """A listagem devolve os itens no formato esperado."""
        resposta = cliente.get('/api/servidores?limite=3')
        assert resposta.status_code == 200
        assert len(resposta.json['itens']) == 3
        assert 'total' in resposta.json

    def test_listar_com_sexo_invalido(self, cliente):
        """Sexo fora do esperado vira 400."""
        resposta = cliente.get('/api/servidores?sexo=X')
        assert resposta.status_code == 400
        assert 'erro' in resposta.json

    def test_listar_com_apto_invalido(self, cliente):
        """Valor de apto que nao e booleano vira 400."""
        resposta = cliente.get('/api/servidores?apto=talvez')
        assert resposta.status_code == 400

    def test_listar_com_limite_nao_numerico(self, cliente):
        """Limite nao numerico vira 400."""
        resposta = cliente.get('/api/servidores?limite=muitos')
        assert resposta.status_code == 400

    def test_listar_com_limite_acima_do_maximo(self, cliente):
        """Limite acima de 200 vira 400."""
        resposta = cliente.get('/api/servidores?limite=5000')
        assert resposta.status_code == 400

    def test_listar_com_deslocamento_negativo(self, cliente):
        """Deslocamento negativo vira 400."""
        resposta = cliente.get('/api/servidores?deslocamento=-1')
        assert resposta.status_code == 400

    def test_obter_servidor_existente(self, cliente):
        """Buscar por id devolve o servidor."""
        resposta = cliente.get('/api/servidores/1')
        assert resposta.status_code == 200
        assert resposta.json['id'] == 1

    def test_obter_servidor_inexistente(self, cliente):
        """Id inexistente vira 404."""
        resposta = cliente.get('/api/servidores/99999')
        assert resposta.status_code == 404
        assert 'erro' in resposta.json

    def test_resumo_responde(self, cliente):
        """A rota de resumo devolve os indicadores."""
        resposta = cliente.get('/api/resumo')
        assert resposta.status_code == 200
        assert 'total_elegiveis' in resposta.json

    def test_avaliar_cria_registro(self, cliente):
        """POST /api/avaliar aplica a regra nos dados enviados."""
        resposta = cliente.post('/api/avaliar', json={
            'codsexo': 'F',
            'datanascimento': '1960-01-01',
            'dataocorringressoorgao': '1990-01-01',
        })
        assert resposta.status_code == 201
        assert resposta.json['aposentavel'] is True
        assert resposta.json['idade'] == 66

    def test_avaliar_sem_json(self, cliente):
        """Corpo que nao e JSON vira 400."""
        resposta = cliente.post('/api/avaliar', data='nao e json')
        assert resposta.status_code == 400

    def test_avaliar_sem_campos_obrigatorios(self, cliente):
        """Falta de campo obrigatorio vira 400."""
        resposta = cliente.post('/api/avaliar', json={'codsexo': 'F'})
        assert resposta.status_code == 400
        assert 'datanascimento' in resposta.json['erro']

    def test_avaliar_com_data_em_formato_errado(self, cliente):
        """Data fora do formato ISO vira 400."""
        resposta = cliente.post('/api/avaliar', json={
            'codsexo': 'F',
            'datanascimento': '01/01/1960',
            'dataocorringressoorgao': '1990-01-01',
        })
        assert resposta.status_code == 400

    def test_avaliar_com_sexo_invalido(self, cliente):
        """Sexo fora da regra vira 400."""
        resposta = cliente.post('/api/avaliar', json={
            'codsexo': 'X',
            'datanascimento': '1960-01-01',
            'dataocorringressoorgao': '1990-01-01',
        })
        assert resposta.status_code == 400

    def test_rota_inexistente_devolve_json(self, cliente):
        """Erro 404 também sai em JSON, nao em HTML."""
        resposta = cliente.get('/api/nao-existe')
        assert resposta.status_code == 404
        assert resposta.json['erro'] == 'recurso nao encontrado'
