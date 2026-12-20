import csv
import tempfile
import unittest
from pathlib import Path

from analise import carregar_vendas, conferir_sql, gerar_relatorio, resumir

BASE = Path(__file__).resolve().parents[1] / "data" / "vendas.csv"


class TestAnalise(unittest.TestCase):
    def setUp(self):
        self.dados = carregar_vendas(BASE)

    def test_totais_esperados(self):
        indicadores, mensal, categorias = resumir(self.dados)
        self.assertEqual(indicadores["vendas"], 15)
        self.assertEqual(indicadores["unidades"], 61)
        self.assertEqual(indicadores["receita_centavos"], 480900)
        self.assertEqual(mensal.receita_centavos.sum(), indicadores["receita_centavos"])
        self.assertEqual(categorias.receita_centavos.sum(), indicadores["receita_centavos"])

    def test_total_pandas_e_sql(self):
        conferir_sql(self.dados, *resumir(self.dados))

    def test_divergencia_sql_detectada(self):
        indicadores, mensal, categorias = resumir(self.dados)
        indicadores["receita_centavos"] += 1
        with self.assertRaises(ValueError):
            conferir_sql(self.dados, indicadores, mensal, categorias)

    def test_ids_duplicados_rejeitados(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "vendas.csv"
            texto = BASE.read_text(encoding="utf-8")
            arquivo.write_text(texto + texto.splitlines()[1] + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                carregar_vendas(arquivo)

    def test_quantidade_invalida(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "vendas.csv"
            arquivo.write_text(BASE.read_text(encoding="utf-8").replace(",3,5900", ",-3,5900"), encoding="utf-8")
            with self.assertRaises(ValueError):
                carregar_vendas(arquivo)

    def test_textos_em_branco_rejeitados(self):
        colunas = ["id", "data", "categoria", "produto", "quantidade", "preco_unitario_centavos"]
        for coluna in ("categoria", "produto"):
            for valor in (" ", "\t", "\u00a0"):
                with self.subTest(coluna=coluna, valor=valor):
                    with tempfile.TemporaryDirectory() as pasta:
                        arquivo = Path(pasta) / "vendas.csv"
                        registro = dict(zip(colunas, ["1", "2026-01-05", "Acessórios", "Cabo USB", "1", "1900"]))
                        registro[coluna] = valor
                        with arquivo.open("w", encoding="utf-8", newline="") as destino:
                            writer = csv.DictWriter(destino, fieldnames=colunas)
                            writer.writeheader()
                            writer.writerow(registro)
                        with self.assertRaisesRegex(ValueError, coluna):
                            carregar_vendas(arquivo)

    def test_relatorio_reproduzivel(self):
        with tempfile.TemporaryDirectory() as pasta:
            gerar_relatorio(BASE, pasta)
            self.assertTrue((Path(pasta) / "relatorio.md").is_file())
            self.assertTrue((Path(pasta) / "receita_mensal.csv").is_file())
            self.assertTrue((Path(pasta) / "receita_categoria.csv").is_file())
            self.assertIn("Pandas e SQLite coincidem", (Path(pasta) / "relatorio.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
