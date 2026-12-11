"""Suíte de testes unitários — Análise Demográfica e Emissões de GEE (SEEG + IBGE).

Execução 100% offline com DataFrames sintéticos e backend Matplotlib ``Agg``.
"""

from __future__ import annotations

from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from cli_utils import (
    exibir_paginado,
    exibir_tabela_dinamica,
    formatar_br,
    selecionar_anos,
    selecionar_itens,
)
from modulos.demografico import (
    m1_consulta_detalhada,
    m1_grafico_comparativo_ufs,
    m1_visao_geral,
)
from modulos.estados import (
    m2_consulta_detalhada_estado,
    m2_graficos_estado,
    m2_visao_geral_estados,
)
from modulos.exploracao import (
    m4_estatisticas_anos,
    m4_filtro_avancado,
    m4_selecionar_colunas,
)
from modulos.setores import (
    m3_consulta_setorial_pivot,
    m3_grafico_evolucao_setor,
    m3_grafico_ranking_setores_ano,
    m3_validade_e_setores,
)
from repositorio import RepositorioDados, limpar_valor_populacao


class TestCliUtils(unittest.TestCase):
    """Testes de formatação PT-BR, seletores, paginação e tabelas dinâmicas."""

    def test_formatar_br(self) -> None:
        self.assertEqual(formatar_br(1234567.89), "1.234.567,89")
        self.assertEqual(formatar_br(207750291, 0), "207.750.291")
        self.assertEqual(formatar_br(float("nan")), "NaN")

    def test_selecionar_itens_multiplos_e_unico(self) -> None:
        buf = io.StringIO()
        with patch("builtins.input", return_value="2,1,2"), redirect_stdout(buf):
            res = selecionar_itens(["AM", "SP", "RJ"], "UFs", multiplos=True)
        self.assertEqual(res, ["SP", "AM"])

        with patch("builtins.input", return_value="1,2"), redirect_stdout(buf):
            res_unico = selecionar_itens(["AM", "SP"], "UF", multiplos=False)
        self.assertEqual(res_unico, [])

    def test_selecionar_anos_literais_indices_e_intervalo_parcial(self) -> None:
        anos = [2018, 2019, 2020, 2021]
        buf = io.StringIO()

        with patch("builtins.input", return_value="1:2, 2021"), redirect_stdout(buf):
            self.assertEqual(selecionar_anos(anos), [2018, 2019, 2021])

        with patch("builtins.input", return_value="2020:2025"), redirect_stdout(buf):
            self.assertEqual(selecionar_anos(anos), [2020, 2021])

    def test_exibir_paginado_e_tabela_dinamica(self) -> None:
        df = pd.DataFrame(
            {
                "Nível 1 - Setor": pd.Categorical(["Energia", "Resíduos"]),
                "Ano": pd.array([2020, 2020], dtype="Int64"),
                "Emissões_Ano": [1500.5, 250.0],
            }
        )
        buf = io.StringIO()
        with patch("builtins.input", return_value="1:1"), redirect_stdout(buf):
            exibir_paginado(df)
        self.assertIn("1.500,50", buf.getvalue())

        buf_pivot = io.StringIO()
        with redirect_stdout(buf_pivot):
            exibir_tabela_dinamica(df, ["Nível 1 - Setor"], "Ano")
        self.assertIn("1.500,50", buf_pivot.getvalue())


class TestRepositorioDados(unittest.TestCase):
    """Testes da camada de ETL, segurança de download e limpeza IBGE."""

    def test_limpar_valor_populacao_int_float_e_nota(self) -> None:
        self.assertEqual(limpar_valor_populacao(21558), 21558)
        self.assertEqual(limpar_valor_populacao(12345.0), 12345)
        self.assertEqual(limpar_valor_populacao("461.748(1)"), 461748)
        self.assertEqual(limpar_valor_populacao(None), 0)

    def test_baixar_seguro_bloqueia_http(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                RepositorioDados._baixar_seguro(
                    "http://exemplo.inseguro/dados.xlsx",
                    Path(tmp) / "dados.xlsx",
                )

    def test_melt_e_cruzamento_per_capita(self) -> None:
        df_largo = pd.DataFrame(
            {
                "Estado": ["SP", "SP", "AM"],
                "Nível 1 - Setor": [
                    "Energia",
                    "Agropecuária",
                    "Mudança de Uso da Terra e Floresta",
                ],
                "Atividade Econômica": ["Transportes", "Pecuária", "Floresta"],
                "Gás": ["CO2", "CH4", "CO2"],
                "Emissão / Remoção / Bunker": ["Emissão", "Emissão", "Remoção"],
                "2020": [1000.0, 500.0, -300.0],
                "2021": [1200.0, 550.0, -250.0],
            }
        )
        df_ibge = pd.DataFrame(
            {"UF": ["SP", "AM"], "COD. UF": [35, 13], "POPULAÇÃO": [1000, 500]}
        )

        with tempfile.TemporaryDirectory() as tmp:
            repo = RepositorioDados(diretorio=Path(tmp))
            repo._df_seeg_largo = df_largo
            repo._df_ibge = df_ibge

            df_longo = repo.obter_seeg_longo()
            self.assertEqual(len(df_longo), 6)
            self.assertTrue(repo.cache_seeg_longo.exists())

            df_comb = repo.obter_combinado_uf()
            sp = df_comb[df_comb["UF"] == "SP"].iloc[0]
            self.assertAlmostEqual(float(sp["EMISSÕES_TOTAIS"]), 3250.0)
            self.assertAlmostEqual(float(sp["EMISSÕES_PER_CAPITA"]), 3.25)


class TestModulosAnaliticos(unittest.TestCase):
    """Testes integrados dos 4 módulos analíticos (incluindo gráficos)."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = RepositorioDados(diretorio=Path(self._tmp.name))
        self.df_largo = pd.DataFrame(
            {
                "Estado": ["SP", "SP", "AM", "AM"],
                "Nível 1 - Setor": [
                    "Energia",
                    "Agropecuária",
                    "Mudança de Uso da Terra e Floresta",
                    "Resíduos",
                ],
                "Atividade Econômica": [
                    "Transportes",
                    "Pecuária",
                    "Floresta",
                    "Saneamento",
                ],
                "Gás": ["CO2", "CH4", "CO2", "CH4"],
                "Emissão / Remoção / Bunker": [
                    "Emissão",
                    "Emissão",
                    "Remoção",
                    "Emissão",
                ],
                "2020": [1_000_000.0, 500_000.0, -300_000.0, 100_000.0],
                "2021": [1_200_000.0, 550_000.0, -250_000.0, 110_000.0],
            }
        )
        self.repo._df_seeg_largo = self.df_largo
        self.repo._df_ibge = pd.DataFrame(
            {
                "UF": ["SP", "AM"],
                "COD. UF": [35, 13],
                "POPULAÇÃO": [44_000_000, 4_000_000],
            }
        )
        self.df_longo = self.repo.obter_seeg_longo()
        self.df_comb = self.repo.obter_combinado_uf()

    def tearDown(self) -> None:
        plt.close("all")
        self._tmp.cleanup()

    def test_modulo_1_completo(self) -> None:
        with patch.object(plt, "show"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                m1_visao_geral(self.df_comb)
            self.assertIn("44.000.000", buf.getvalue())

            with patch("builtins.input", side_effect=["", ""]), redirect_stdout(buf):
                m1_consulta_detalhada(self.df_comb)

            with patch("builtins.input", side_effect=[""]), redirect_stdout(buf):
                m1_grafico_comparativo_ufs(self.df_comb)

    def test_modulo_2_e_legenda_limpa(self) -> None:
        with patch.object(plt, "show"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                m2_visao_geral_estados(self.df_longo)
            with (
                patch("builtins.input", side_effect=["", "", "", ""]),
                redirect_stdout(buf),
            ):
                m2_consulta_detalhada_estado(self.df_longo)

            plt.close("all")
            with (
                patch("builtins.input", side_effect=["2", "2", "1", "0"]),
                redirect_stdout(buf),
            ):
                m2_graficos_estado(self.df_longo)
            legenda = [t.get_text() for t in plt.gca().get_legend().get_texts()]
            self.assertEqual(len(legenda), 1)

    def test_modulo_3_e_ranking_com_remocao_negativa(self) -> None:
        with patch.object(plt, "show"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                m3_validade_e_setores(self.df_longo)
            with (
                patch("builtins.input", side_effect=["", "", "", "R"]),
                redirect_stdout(buf),
            ):
                m3_consulta_setorial_pivot(self.df_longo, incluir_gas=False)
            with patch("builtins.input", side_effect=["1"]), redirect_stdout(buf):
                m3_grafico_evolucao_setor(self.df_longo)

            df_mix = pd.DataFrame(
                {
                    "Ano": pd.array([2020, 2020], dtype="Int64"),
                    "Nível 1 - Setor": pd.Categorical(
                        ["Agropecuária", "Mudança de Uso da Terra e Floresta"]
                    ),
                    "Emissões_Ano": [100.0, -80.0],
                }
            )
            plt.close("all")
            with patch("builtins.input", side_effect=["1"]), redirect_stdout(buf):
                m3_grafico_ranking_setores_ano(df_mix)
            rotulos = [t.get_text() for t in plt.gca().texts]
            self.assertEqual(rotulos[0], "100,0%")
            self.assertEqual(rotulos[-1], "-80,0%")

    def test_modulo_4_e_count_inteiro(self) -> None:
        buf = io.StringIO()
        with patch("builtins.input", side_effect=["1,2", ""]), redirect_stdout(buf):
            m4_selecionar_colunas(self.df_largo)
        with patch("builtins.input", side_effect=["1", "1", ""]), redirect_stdout(buf):
            m4_filtro_avancado(self.df_largo)

        buf_stats = io.StringIO()
        with (
            patch("builtins.input", side_effect=["", "", ""]),
            redirect_stdout(buf_stats),
        ):
            m4_estatisticas_anos(self.df_largo)
        linha_count = next(
            linha
            for linha in buf_stats.getvalue().splitlines()
            if linha.strip().startswith("count")
        )
        self.assertNotIn(",00", linha_count)


if __name__ == "__main__":
    unittest.main()
