"""
Camada de servico: le os dados, aplica as regras e monta os resultados.

Fica entre o repositorio (acesso aos dados) e as rotas (formato HTTP). O
servico nao sabe nada sobre JSON nem sobre codigos de status.
"""

import pandas as pd

from .regras import (
    REGRAS,
    avaliar,
    idade_em_anos,
    tempo_de_servico_em_anos,
)

# Colunas que o relatorio de saida deve ter, nesta ordem.
COLUNAS_RELATORIO = ['id', 'nome', 'codsexo', 'idade', 'tempo_servico', 'aposentavel']


class ServidorNaoEncontrado(Exception):
    """Levantada quando se procura um servidor por um id inexistente."""


class ServicoAposentabilidade:
    """Analisa a elegibilidade a aposentadoria de um conjunto de servidores.

    Atributos:
        df (pandas.DataFrame): Dados carregados, com datas ja convertidas.
    """

    def __init__(self, caminho_dados, data_referencia):
        """Carrega os dados e converte as colunas de data.

        Args:
            caminho_dados (str): Caminho do arquivo CSV com os servidores.
            data_referencia (datetime.datetime): Data usada como "hoje".
        """
        self.data_referencia = pd.Timestamp(data_referencia)
        self.df = self._carregar(caminho_dados)

    def _carregar(self, caminho_dados):
        """Le o CSV e converte as datas para o tipo datetime do Pandas.

        O CSV guarda as datas no formato ISO (AAAA-MM-DD), que ja e o que o
        Pandas entende, entao nao ha conversao de serial do Excel aqui como
        havia no script original.

        Args:
            caminho_dados (str): Caminho do arquivo CSV.

        Returns:
            pandas.DataFrame: DataFrame com os dados e as colunas de data ja
                convertidas.
        """
        df = pd.read_csv(caminho_dados)
        for coluna in ['datanascimento', 'dataocorringressoorgao']:
            df[coluna] = pd.to_datetime(df[coluna], format='%Y-%m-%d')
        return df

    def calcular_idade(self, datanascimento):
        """Calcula a idade em anos completos na data de referencia.

        Args:
            datanascimento (pandas.Timestamp): Data de nascimento.

        Returns:
            int: Idade em anos.
        """
        return idade_em_anos(datanascimento, self.data_referencia)

    def calcular_tempo_servico(self, data_ingresso):
        """Calcula o tempo de servico em anos completos na data de referencia.

        Args:
            data_ingresso (pandas.Timestamp): Data de ingresso no orgao.

        Returns:
            int: Tempo de servico em anos.
        """
        return tempo_de_servico_em_anos(data_ingresso, self.data_referencia)

    def classificar(self):
        """Aplica a regra a todos os servidores e devolve o relatorio.

        Returns:
            pandas.DataFrame: Colunas id, nome, codsexo, idade, tempo_servico e
                aposentavel.
        """
        df = self.df.copy()
        df['idade'] = df['datanascimento'].apply(self.calcular_idade)
        df['tempo_servico'] = df['dataocorringressoorgao'].apply(
            self.calcular_tempo_servico
        )

        def elegivel(linha):
            """Aplica a regra que corresponde ao sexo do servidor."""
            regra = REGRAS.get(linha['codsexo'])
            if regra is None:
                return False
            return (
                linha['idade'] > regra['idade_minima']
                and linha['tempo_servico'] > regra['servico_minimo']
            )

        df['aposentavel'] = df.apply(elegivel, axis=1)
        return df[COLUNAS_RELATORIO]

    def obter_servidor(self, identificador):
        """Busca um servidor pelo id.

        Args:
            identificador (int): Id do servidor.

        Returns:
            dict: Dados do servidor, com idade, tempo de servico e o resultado
                da regra.

        Raises:
            ServidorNaoEncontrado: Se nao houver servidor com esse id.
        """
        linhas = self.df[self.df['id'] == identificador]
        if linhas.empty:
            raise ServidorNaoEncontrado(
                'servidor com id {0} nao encontrado'.format(identificador)
            )

        linha = linhas.iloc[0]
        resultado = avaliar(
            linha['codsexo'],
            linha['datanascimento'].date(),
            linha['dataocorringressoorgao'].date(),
            self.data_referencia.date(),
        )
        resultado['id'] = int(linha['id'])
        resultado['nome'] = linha['nome']
        resultado['orgao'] = linha['orgao']
        return resultado

    def listar_servidores(self, sexo=None, somente_aptos=False, limite=50, deslocamento=0):
        """Lista servidores, com filtros opcionais e paginacao.

        Args:
            sexo (str): 'F' ou 'M' para filtrar por sexo.
            somente_aptos (bool): Quando verdadeiro, devolve so os elegiveis.
            limite (int): Numero maximo de registros na resposta.
            deslocamento (int): Quantos registros pular antes de responder.

        Returns:
            dict: Total de registros que atendem ao filtro, o total geral e a
                lista de registros da pagina.
        """
        df = self.classificar()

        if sexo:
            df = df[df['codsexo'] == sexo]
        if somente_aptos:
            df = df[df['aposentavel']]

        total = len(df)
        pagina = df.iloc[deslocamento:deslocamento + limite]

        registros = []
        for _, linha in pagina.iterrows():
            registros.append({
                'id': int(linha['id']),
                'nome': linha['nome'],
                'codsexo': linha['codsexo'],
                'idade': int(linha['idade']),
                'tempo_servico': int(linha['tempo_servico']),
                'aposentavel': bool(linha['aposentavel']),
            })

        return {'total': total, 'total_geral': len(self.df), 'itens': registros}

    def avaliar(self, codsexo, nascimento, ingresso):
        """Aplica a regra a um servidor que nao vem do conjunto de dados.

        Usado pela rota POST /api/avaliar, que recebe os dados no corpo da
        requisicao em vez de ler do arquivo.

        Args:
            codsexo (str): 'F' ou 'M'.
            nascimento (datetime.date): Data de nascimento.
            ingresso (datetime.date): Data de ingresso no orgao.

        Returns:
            dict: Idade, tempo de servico, se esta apto, a regra aplicada e a
                lista de motivos que impediram a elegibilidade.
        """
        return avaliar(
            codsexo, nascimento, ingresso, self.data_referencia.date()
        )

    def resumo(self):
        """Devolve os indicadores agregados do conjunto de servidores.

        Returns:
            dict: Totais por situacao, por sexo e a faixa etaria dos elegiveis.
        """
        df = self.classificar()
        elegiveis = df[df['aposentavel']]

        por_sexo = {}
        for sexo in ['F', 'M']:
            do_sexo = elegiveis[elegiveis['codsexo'] == sexo]
            por_sexo[sexo] = {
                'quantidade': len(do_sexo),
                'idade_minima': int(do_sexo['idade'].min()) if len(do_sexo) else None,
                'idade_maxima': int(do_sexo['idade'].max()) if len(do_sexo) else None,
            }

        return {
            'total_servidores': len(df),
            'total_elegiveis': len(elegiveis),
            'percentual_elegiveis': (
                round(len(elegiveis) / len(df) * 100, 2) if len(df) else 0.0
            ),
            'por_sexo': por_sexo,
        }
