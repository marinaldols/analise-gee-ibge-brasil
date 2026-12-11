"""Módulo 1: Análise Demográfica e Per Capita (SEEG + IBGE).

Autor:
    Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from cli_utils import (
    aplicar_formato_eixo_br,
    formatar_br,
    ler_entrada,
    selecionar_anos,
    selecionar_itens,
)
from config import REGEX_ANO
from repositorio import RepositorioDados


def m1_visao_geral(df: pd.DataFrame) -> None:
    """Exibe ranking das UFs com população, emissões em milhões, per capita e % positivo."""
    print("\n--- Visão Geral: População x Emissões por UF ---")
    vis = df.copy()
    total_positivo = vis.loc[vis["EMISSÕES_TOTAIS"] > 0, "EMISSÕES_TOTAIS"].sum()
    vis["% REPRESENTAÇÃO"] = (
        (vis["EMISSÕES_TOTAIS"] / total_positivo * 100) if total_positivo else 0.0
    )
    vis = vis.sort_values(by="EMISSÕES_TOTAIS", ascending=False)

    saida = pd.DataFrame(
        {
            "UF": vis["UF"],
            "COD. UF": vis["COD. UF"].astype(int),
            "POPULAÇÃO": vis["POPULAÇÃO"].apply(lambda x: formatar_br(x, 0)),
            "EMISSÕES (Milhões)": (vis["EMISSÕES_TOTAIS"] / 1_000_000).apply(
                formatar_br
            ),
            "PER CAPITA": vis["EMISSÕES_PER_CAPITA"].apply(formatar_br),
            "% REPRESENTAÇÃO": vis["% REPRESENTAÇÃO"].apply(
                lambda x: f"{formatar_br(x)}%"
            ),
        }
    )
    print(saida.to_string(index=False))


def m1_consulta_detalhada(df: pd.DataFrame) -> None:
    """Consulta emissões anuais e per capita filtrando por UFs e anos selecionados."""
    ufs = sorted(df["UF"].unique().tolist())
    ufs_sel = selecionar_itens(ufs, "UFs disponíveis", multiplos=True, colunas=5)
    if not ufs_sel:
        return

    anos = sorted(int(c) for c in df.columns if REGEX_ANO.match(str(c)))
    anos_sel = selecionar_anos(anos)
    if not anos_sel:
        return

    filtrado = df[df["UF"].isin(ufs_sel)]
    registros = []
    for _, linha in filtrado.iterrows():
        pop = int(linha["POPULAÇÃO"])
        for ano in anos_sel:
            emissao = float(linha[str(ano)])
            registros.append(
                {
                    "UF": linha["UF"],
                    "COD. UF": int(linha["COD. UF"]),
                    "POPULAÇÃO": formatar_br(pop, 0),
                    "ANO": ano,
                    "EMISSÕES (Milhões)": formatar_br(emissao / 1_000_000),
                    "PER CAPITA": formatar_br(emissao / pop if pop > 0 else 0.0),
                }
            )

    print("\n--- Resultados Detalhados (UF x Ano) ---")
    print(pd.DataFrame(registros).to_string(index=False))


def m1_grafico_comparativo_ufs(df: pd.DataFrame) -> None:
    """Plota evolução histórica comparativa de emissões entre múltiplas UFs."""
    ufs = sorted(df["UF"].unique().tolist())
    ufs_sel = selecionar_itens(
        ufs, "UFs para comparar no gráfico", multiplos=True, colunas=5
    )
    if not ufs_sel:
        return

    anos_str = sorted([c for c in df.columns if REGEX_ANO.match(str(c))], key=int)
    df_longo = df[df["UF"].isin(ufs_sel)][["UF", *anos_str]].melt(
        id_vars="UF", var_name="Ano", value_name="Emissões"
    )
    df_longo["Ano"] = df_longo["Ano"].astype(int)
    media = df_longo["Emissões"].mean()

    plt.figure(figsize=(14, 8))
    sns.lineplot(
        data=df_longo, x="Ano", y="Emissões", hue="UF", marker="o", linewidth=2
    )
    plt.axhline(
        y=media, color="orange", linestyle="--", label=f"Média: {formatar_br(media)}"
    )

    for uf in ufs_sel:
        sub = df_longo[df_longo["UF"] == uf]
        if not sub.empty:
            pico = sub.loc[sub["Emissões"].idxmax()]
            plt.text(
                pico["Ano"],
                pico["Emissões"],
                str(uf),
                fontsize=9,
                fontweight="bold",
                ha="left",
            )

    plt.title("Evolução das Emissões de GEE por UF (ton CO2e)", fontsize=15)
    plt.xlabel("Ano")
    plt.ylabel("Emissões (ton CO2e)")
    plt.xticks(sorted(df_longo["Ano"].unique()), rotation=45)
    aplicar_formato_eixo_br(plt.gca().yaxis, casas=0)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend(title="UF", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.show()


def menu_modulo_1(repo: RepositorioDados) -> None:
    """Controla a navegação do Módulo 1 (Demográfico e Per Capita)."""
    df = repo.obter_combinado_uf()
    while True:
        print("\n=== MÓDULO 1: DEMOGRÁFICO E PER CAPITA (SEEG + IBGE) ===")
        print("[1] Visão Geral por UF (População, Emissões, Per Capita, %)")
        print("[2] Consulta Detalhada por UF e Ano")
        print("[3] Gráfico Comparativo de Evolução entre UFs")
        print("[0] Voltar")
        match ler_entrada("Opção: "):
            case "1":
                m1_visao_geral(df)
            case "2":
                m1_consulta_detalhada(df)
            case "3":
                m1_grafico_comparativo_ufs(df)
            case "0":
                return
            case _:
                print("Opção inválida.")
