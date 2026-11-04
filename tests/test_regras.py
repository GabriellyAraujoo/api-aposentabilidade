"""
Testes das regras de negocio.

Esta camada nao depende de Flask nem de Pandas: sao funcoes puras, testadas
com os casos de borda que mais importam, as faixas exatas dos limites da
regra.
"""

from datetime import date

import pytest

from app.regras import (
    DadosInvalidos,
    avaliar,
    idade_em_anos,
    tempo_de_servico_em_anos,
)

REFERENCIA = date(2026, 11, 3)


class TestIdadeEmAnos:
    """Testes do calculo de idade em anos completos."""

    def test_idade_exata_no_aniversario(self):
        """No dia do aniversario a idade ja virou o ano novo."""
        assert idade_em_anos(date(1966, 11, 3), REFERENCIA) == 60

    def test_idade_um_dia_antes_do_aniversario(self):
        """Um dia antes do aniversario a idade ainda e do ano anterior."""
        assert idade_em_anos(date(1966, 11, 4), REFERENCIA) == 59

    def test_idade_um_dia_depois_do_aniversario(self):
        """Um dia depois do aniversario a idade virou."""
        assert idade_em_anos(date(1966, 11, 2), REFERENCIA) == 60

    def test_nascimento_no_mes_de_fevereiro_em_ano_bissexto(self):
        """Nascimento em 29 de fevereiro e tratado pela data de referencia."""
        assert idade_em_anos(date(2000, 2, 29), date(2026, 2, 28)) == 25

    def test_nascimento_no_ano_da_referencia(self):
        """Quem nasce no ano da referencia tem zero anos."""
        assert idade_em_anos(date(2026, 1, 1), REFERENCIA) == 0


class TestTempoDeServico:
    """Testes do calculo de tempo de servico."""

    def test_tempo_de_servico_exato(self):
        """Conta os anos completos de servico."""
        assert tempo_de_servico_em_anos(date(2016, 11, 3), REFERENCIA) == 10

    def test_tempo_de_servico_um_dia_antes(self):
        """Um dia antes do aniversario de servico, ainda nao conta."""
        assert tempo_de_servico_em_anos(date(2016, 11, 4), REFERENCIA) == 9

    def test_tempo_de_servico_mes_diferente(self):
        """Compara dia e mes, nao so o ano."""
        assert tempo_de_servico_em_anos(date(2016, 12, 3), REFERENCIA) == 9


class TestAvaliar:
    """Testes da regra de elegibilidade."""

    def test_feminino_elegivel(self):
        """Mulher com mais de 60 anos e mais de 10 anos de servico e elegivel."""
        resultado = avaliar('F', date(1960, 1, 1), date(1990, 1, 1), REFERENCIA)
        assert resultado['aposentavel'] is True
        assert resultado['idade'] == 66
        assert resultado['tempo_servico'] == 36
        assert resultado['motivos'] == []

    def test_masculino_elegivel(self):
        """Homem com mais de 65 anos e mais de 15 anos de servico e elegivel."""
        resultado = avaliar('M', date(1955, 1, 1), date(1985, 1, 1), REFERENCIA)
        assert resultado['aposentavel'] is True
        assert resultado['motivos'] == []

    def test_idade_no_limite_nao_elegivel(self):
        """A regra exige mais de 60 anos, entao 60 nao passa."""
        resultado = avaliar('F', date(1966, 11, 3), date(1990, 1, 1), REFERENCIA)
        assert resultado['aposentavel'] is False
        assert len(resultado['motivos']) == 1
        assert 'idade' in resultado['motivos'][0]

    def test_servico_no_limite_nao_elegivel(self):
        """A regra exige mais de 10 anos de servico, entao 10 nao passa."""
        resultado = avaliar('F', date(1960, 1, 1), date(2016, 11, 3), REFERENCIA)
        assert resultado['aposentavel'] is False
        assert len(resultado['motivos']) == 1
        assert 'servico' in resultado['motivos'][0]

    def test_dos_prazos_falha_ao_mesmo_tempo(self):
        """Quem falha nos dois criterios recebe os dois motivos."""
        resultado = avaliar('M', date(1990, 1, 1), date(2025, 1, 1), REFERENCIA)
        assert resultado['aposentavel'] is False
        assert len(resultado['motivos']) == 2

    def test_regra_aplicada_vem_no_resultado(self):
        """A resposta traz os parametros da regra aplicada."""
        resultado = avaliar('M', date(1950, 1, 1), date(1980, 1, 1), REFERENCIA)
        assert resultado['regra'] == {'idade_minima': 65, 'servico_minimo': 15}

    def test_sexo_desconhecido_levanta_erro(self):
        """Sexo fora da regra e erro de entrada."""
        with pytest.raises(DadosInvalidos):
            avaliar('X', date(1960, 1, 1), date(1990, 1, 1), REFERENCIA)

    def test_ingresso_antes_do_nascimento_levanta_erro(self):
        """Data de ingresso anterior ao nascimento e invalida."""
        with pytest.raises(DadosInvalidos):
            avaliar('F', date(1990, 1, 1), date(1980, 1, 1), REFERENCIA)

    def test_data_ausente_levanta_erro(self):
        """Falta de data e erro de entrada."""
        with pytest.raises(DadosInvalidos):
            avaliar('F', None, date(1990, 1, 1), REFERENCIA)
