"""Análise reproduzível de uma base sintética de vendas."""
import argparse
from pathlib import Path
import sqlite3

import pandas as pd

COLUNAS = {"id", "data", "categoria", "produto", "quantidade", "preco_unitario_centavos"}


def carregar_vendas(caminho):
    """Valida a estrutura da base e calcula o valor de cada operação em centavos."""
    dados = pd.read_csv(caminho, dtype=str)
    if COLUNAS != set(dados.columns):
        raise ValueError("Colunas inválidas.")
    if dados.empty or dados.isna().any().any():
        raise ValueError("A base deve conter registros completos.")
    for coluna in ("categoria", "produto"):
        if dados[coluna].str.strip().eq("").any():
            raise ValueError(f"{coluna}: não pode conter apenas espaços.")
    for coluna in ("id", "quantidade", "preco_unitario_centavos"):
        if not dados[coluna].str.fullmatch(r"[0-9]+").all():
            raise ValueError(f"{coluna}: esperado número inteiro não negativo.")
        dados[coluna] = dados[coluna].astype("int64")
    if dados["id"].duplicated().any() or (dados["id"] == 0).any():
        raise ValueError("IDs devem ser únicos e positivos.")
    if (dados["quantidade"] <= 0).any() or (dados["preco_unitario_centavos"] <= 0).any():
        raise ValueError("Quantidade e preço devem ser positivos.")
    dados["data"] = pd.to_datetime(dados["data"], format="%Y-%m-%d", errors="raise")
    dados["mes"] = dados["data"].dt.strftime("%Y-%m")
    dados["receita_centavos"] = dados["quantidade"] * dados["preco_unitario_centavos"]
    return dados


def resumir(dados):
    receita = int(dados["receita_centavos"].sum())
    indicadores = {
        "receita_centavos": receita,
        "vendas": len(dados),
        "unidades": int(dados["quantidade"].sum()),
        "ticket_medio_centavos": receita / len(dados),
    }
    mensal = dados.groupby("mes", as_index=False).agg(
        receita_centavos=("receita_centavos", "sum"),
        vendas=("id", "count"),
        unidades=("quantidade", "sum"),
    )
    categorias = dados.groupby("categoria", as_index=False).agg(
        receita_centavos=("receita_centavos", "sum"),
        unidades=("quantidade", "sum"),
    ).sort_values(["receita_centavos", "categoria"], ascending=[False, True])
    return indicadores, mensal, categorias


def conferir_sql(dados, indicadores, mensal, categorias):
    """Recalcula totais e agrupamentos via SQLite para confrontar com o Pandas."""
    with sqlite3.connect(":memory:") as conexao:
        dados[["mes", "categoria", "quantidade", "preco_unitario_centavos"]].to_sql(
            "vendas", conexao, index=False, if_exists="replace"
        )
        total = conexao.execute(
            "SELECT SUM(quantidade * preco_unitario_centavos), COUNT(*), SUM(quantidade) FROM vendas"
        ).fetchone()
        por_mes = conexao.execute(
            "SELECT mes, SUM(quantidade * preco_unitario_centavos), COUNT(*), SUM(quantidade) "
            "FROM vendas GROUP BY mes ORDER BY mes"
        ).fetchall()
        por_categoria = conexao.execute(
            "SELECT categoria, SUM(quantidade * preco_unitario_centavos), SUM(quantidade) "
            "FROM vendas GROUP BY categoria ORDER BY 2 DESC, categoria"
        ).fetchall()
    esperado = (indicadores["receita_centavos"], indicadores["vendas"], indicadores["unidades"])
    if total != esperado or por_mes != list(mensal.itertuples(index=False, name=None)) or por_categoria != list(categorias.itertuples(index=False, name=None)):
        raise ValueError("Divergência entre Pandas e SQL.")


def moeda(centavos):
    return f"R$ {centavos / 100:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def gerar_relatorio(caminho, saida):
    dados = carregar_vendas(caminho)
    indicadores, mensal, categorias = resumir(dados)
    conferir_sql(dados, indicadores, mensal, categorias)
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    mensal.to_csv(saida / "receita_mensal.csv", index=False)
    categorias.to_csv(saida / "receita_categoria.csv", index=False)
    linhas = [
        "# Resultado da análise", "",
        "Base sintética, sem dados reais de clientes ou empresas.", "",
        f"- Receita total: {moeda(indicadores['receita_centavos'])}",
        f"- Operações: {indicadores['vendas']}",
        f"- Unidades: {indicadores['unidades']}",
        f"- Ticket médio por operação: {moeda(indicadores['ticket_medio_centavos'])}",
        "", "## Receita por mês", "",
        "| Mês | Receita | Operações | Unidades |", "|---|---:|---:|---:|",
    ]
    for row in mensal.itertuples(index=False):
        linhas.append(f"| {row.mes} | {moeda(row.receita_centavos)} | {row.vendas} | {row.unidades} |")
    linhas += ["", "## Receita por categoria", "", "| Categoria | Receita | Unidades |", "|---|---:|---:|"]
    for row in categorias.itertuples(index=False):
        linhas.append(f"| {row.categoria} | {moeda(row.receita_centavos)} | {row.unidades} |")
    linhas += ["", "Validação independente: os resultados de Pandas e SQLite coincidem.", ""]
    (saida / "relatorio.md").write_text("\n".join(linhas), encoding="utf-8")
    return indicadores


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dados", type=Path, default=Path("data/vendas.csv"))
    parser.add_argument("--saida", type=Path, default=Path("resultados"))
    args = parser.parse_args()
    gerar_relatorio(args.dados, args.saida)
    print(f"Relatório e tabelas gerados em {args.saida}.")


if __name__ == "__main__":
    main()
