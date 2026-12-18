# Análise de dados de vendas

Projeto demonstrativo de Python, Pandas e SQL (SQLite), voltado à extração de indicadores de uma base sintética de vendas. Nenhum dado pertence a clientes ou empresas reais.

## Resultado da demonstração

| Indicador | Valor |
| --- | ---: |
| Receita total | R$ 4.809,00 |
| Operações | 15 |
| Unidades vendidas | 61 |
| Ticket médio por operação | R$ 320,60 |

A análise agrupa receita por mês e categoria, rejeita registros inválidos e verifica os totais e agrupamentos de Pandas por meio de consultas SQL independentes.

[Veja o relatório gerado](resultados/relatorio.md) · [Base de exemplo](data/vendas.csv) · [Código](analise.py) · [Testes](tests/test_analise.py)

## Como executar

Requisitos: Python 3.11 ou 3.12.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python analise.py
python -m unittest discover -s tests -v
```

O processamento salva duas tabelas CSV e um relatório Markdown em `resultados/`. Os valores monetários são armazenados em centavos para evitar arredondamentos nas somas. A automação no GitHub Actions executa os testes, gera os resultados e verifica se correspondem aos arquivos versionados.

## Autor

Ronan Damasceno — estudante de Engenharia de Software. [LinkedIn](https://www.linkedin.com/in/ronandamasceno14/).
