# API de Aposentabilidade

API REST em Python que classifica servidores por elegibilidade a aposentadoria.

O domínio é o mesmo do [analisador-aposentabilidade](https://github.com/GabriellyAraujoo/analisador-aposentabilidade),
que é um script de linha de comando. Aqui a mesma regra de negócio vira uma
API com endpoints, validação de entrada, testes automatizados e CI.

![CI](https://github.com/GabriellyAraujoo/api-aposentabilidade/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.9%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)
![Flask](https://img.shields.io/badge/Flask-3.1-202124)

## A regra de negócio

```
Feminino:  mais de 60 anos de idade  e  mais de 10 anos de tempo de serviço
Masculino: mais de 65 anos de idade  e  mais de 15 anos de tempo de serviço
```

O "mais de" é estrito: quem tem exatamente 60 anos e exatamente 10 anos de
serviço ainda não cumpre a regra. Quando não cumpre, a resposta traz **os
motivos**, um por critério que falhou, em vez de um "não" seco.

## Documentação da API

Com o back-end rodando, a documentação interativa gerada pelo Swagger fica em `http://localhost:8080/swagger-ui.html`. Por ela dá para ver todos os endpoints e testar cada um direto no navegador.
## Como rodar

```bash
pip install -r requirements-dev.txt
python gerar_dados.py      # gera o conjunto de dados sintético
python run.py              # sobe em http://127.0.0.1:5000
```

Para rodar os testes:

```bash
python -m pytest -v
python -m pytest --cov=app --cov-report=term-missing
```

## Endpoints

| Método | Rota | O que faz |
|---|---|---|
| `GET` | `/api/saude` | Estado da API e total de servidores carregados |
| `GET` | `/api/servidores` | Lista paginada, com filtros |
| `GET` | `/api/servidores/<id>` | Um servidor, com o resultado da regra |
| `GET` | `/api/resumo` | Indicadores agregados do conjunto |
| `POST` | `/api/avaliar` | Avalia um servidor enviado no corpo da requisição |

**Parâmetros de `GET /api/servidores`:** `sexo` (`F` ou `M`), `apto`
(`true` ou `false`), `limite` (1 a 200, padrão 50) e `deslocamento` (padrão 0).

Exemplo de resposta:

```json
{
  "codsexo": "M",
  "sexo": "Masculino",
  "idade": 66,
  "tempo_servico": 26,
  "aposentavel": true,
  "regra": { "idade_minima": 65, "servico_minimo": 15 },
  "motivos": []
}
```

Quem não é elegível recebe os motivos:

```json
{
  "aposentavel": false,
  "motivos": ["idade 64 nao e maior que 65 anos"]
}
```

Erros saem sempre no mesmo formato, com código HTTP e mensagem:

```json
{ "erro": "parametro 'sexo' invalido: use 'F' ou 'M'" }
```

## Como o código está organizado

```
app/
  regras.py     regra de negócio, função pura, sem Flask e sem Pandas
  servico.py    lê os dados, aplica a regra, monta os resultados
  rotas.py      valida a entrada e devolve JSON
  __init__.py   fábrica da aplicação (create_app)
run.py          ponto de entrada para desenvolvimento
gerar_dados.py  gera o conjunto sintético
dados/          o CSV gerado
tests/          44 testes
```

A separação em camadas é o ponto principal do projeto. A regra de negócio fica
em `regras.py`, que não importa Flask nem Pandas: são funções puras, testáveis
sem servidor, sem banco e sem arquivo. `servico.py` carrega os dados e aplica
a regra. `rotas.py` cuida só do formato HTTP.

## Testes
| Documentação da API | Swagger (springdoc-openapi) |

44 testes, com `pytest`, cobrindo as três camadas:

- **`test_regras.py`** — a regra isolada, com atenção aos limites: exatamente
  60 anos não passa, exatamente 10 anos de serviço não passa, um dia antes do
  aniversário não conta.
- **`test_api.py`** — o serviço e as rotas, usando o cliente de teste do
  Flask (sem subir servidor e sem fazer requisição de rede), com os casos de
  erro: sexo inválido, limite não numérico, limite acima do máximo,
  deslocamento negativo, id inexistente, corpo JSON malformado e campo
  obrigatório faltando.

O CI roda a suíte em quatro versões do Python e publica o relatório de
cobertura.

## CI/CD

- **`.github/workflows/ci.yml`** — a cada push e pull request: instala as
  dependências, gera os dados, roda os testes com cobertura em Python 3.9,
  3.11, 3.12 e 3.13, e roda o `flake8` como análise estática.
- **`.github/workflows/publicar-imagem.yml`** — quando se cria uma tag `v*`,
  constrói a imagem Docker e publica no GitHub Container Registry. É a parte
  de CD: o código que passou nos testes vira uma imagem.

## Docker

```bash
docker build -t api-aposentabilidade .
docker run -p 8000:8000 api-aposentabilidade
```

O container usa o Gunicorn, que é o servidor adequado para produção. O
`flask run` serve só para desenvolvimento.

## Sobre os dados

O estudo de caso original usava a base real da PGFN, com dados pessoais
identificáveis de servidores. Publicar isso expondo informação de terceiros,
então este repositório usa um conjunto **sintético**, gerado por
`gerar_dados.py`, com o mesmo esquema de colunas. Os nomes são inventados a
partir de listas curtas de prenomes e sobrenomes e não correspondem a pessoas
reais. O gerador usa semente fixa, então o arquivo é sempre o mesmo e os
testes ficam determinísticos.

## O que eu quero melhorar

- Substituir o CSV por um banco de verdade, para que a API tenha escrita.
- Paginação por cursor em vez de deslocamento, que não escala bem.
- Autenticação e limite de requisições, para a API poder ficar pública.
