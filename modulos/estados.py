"""Módulo 2: Estados e Atividade Econômica.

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
from repositorio import RepositorioDados


def m2_visao_geral_estados(df: pd.DataFrame) -> None:
    """Exibe soma e média de emissões por estado em escala de milhões."""
    print("\n--- Visão Geral: Soma e Média de Emissões por Estado (Milhões) ---")
    resumo = (
        df.groupby("Estado", observed=True)["Emissões_Ano"]
        .agg(Soma="sum", Media="mean")
        .reset_index()
        .sort_values(by="Soma", ascending=False)
    )
    saida = pd.DataFrame(
        {
            "Estado": resumo["Estado"],
            "Soma (Milhões)": (resumo["Soma"] / 1_000_000).apply(formatar_br),
            "Média (Milhões)": (resumo["Media"] / 1_000_000).apply(formatar_br),
        }
    )
    print(saida.to_string(index=False))


def m2_consulta_detalhada_estado(df: pd.DataFrame) -> None:
    """Filtra por Estado, Setor, Ano e Gás e exibe soma com estatísticas descritivas."""
    atual = df
    for col, titulo in [
        ("Estado", "Estados"),
        ("Nível 1 - Setor", "Setores (Nível 1)"),
    ]:
        opcoes = sorted(atual[col].dropna().unique().tolist())
        sel = selecionar_itens(
            opcoes, titulo, multiplos=True, colunas=5 if col == "Estado" else 1
        )
        if not sel:
            return
        atual = atual[atual[col].isin(sel)]

    anos = sorted(atual["Ano"].dropna().astype(int).unique().tolist())
    anos_sel = selecionar_anos(anos)
    if not anos_sel:
        return
    atual = atual[atual["Ano"].isin(anos_sel)]

    gases = sorted(atual["Gás"].dropna().unique().tolist())
    gases_sel = selecionar_itens(gases, "Gases", multiplos=True, colunas=3)
    if not gases_sel:
        return
    atual = atual[atual["Gás"].isin(gases_sel)].dropna(subset=["Emissões_Ano"])

    if atual.empty:
        print("Nenhum dado encontrado para esta combinação.")
        return

    soma = (
        atual.groupby("Estado", observed=True)["Emissões_Ano"]
        .sum()
        .rename("Emissões_Totais")
    )
    desc = atual.groupby("Estado", observed=True)["Emissões_Ano"].describe()
    tabela = (
        pd.concat([soma, desc], axis=1)
        .sort_values(by="Emissões_Totais", ascending=False)
        .reset_index()
    )

    for col in tabela.columns:
        if col != "Estado":
            casas = 0 if col == "count" else 2
            tabela[col] = tabela[col].apply(lambda x, c=casas: formatar_br(x, c))

    print("\n--- Soma e Estatísticas Descritivas por Estado ---")
    print(tabela.to_string(index=False))


def m2_graficos_estado(df: pd.DataFrame) -> None:
    """Gera gráficos de evolução geral e por atividade econômica para um estado."""
    estados = sorted(df["Estado"].dropna().unique().tolist())
    sel = selecionar_itens(
        estados,
        "Selecione UM Estado",
        multiplos=False,
        permitir_todos_vazio=False,
        colunas=5,
    )
    if not sel:
        return
    estado = sel[0]
    df_est = df[df["Estado"] == estado].dropna(subset=["Ano", "Emissões_Ano"])
    if df_est.empty:
        print(f"Sem dados válidos para {estado}.")
        return

    while True:
        print(f"\n--- Gráficos para {estado} ---")
        print("[1] Evolução Geral (Média e Pico)")
        print("[2] Evolução por Atividade Econômica (Média e Pico)")
        print("[0] Voltar")
        match ler_entrada("Opção: "):
            case "1":
                serie = (
                    df_est.groupby("Ano", observed=True)["Emissões_Ano"]
                    .sum()
                    .reset_index()
                    .sort_values("Ano")
                )
                media = serie["Emissões_Ano"].mean()
                pico = serie.loc[serie["Emissões_Ano"].idxmax()]

                plt.figure(figsize=(12, 7))
                sns.lineplot(
                    data=serie,
                    x="Ano",
                    y="Emissões_Ano",
                    marker="o",
                    linewidth=2,
                    label="Emissão Total",
                )
                plt.axhline(
                    media,
                    color="orange",
                    linestyle="--",
                    label=f"Média: {formatar_br(media)}",
                )
                plt.plot(
                    pico["Ano"],
                    pico["Emissões_Ano"],
                    "o",
                    color="black",
                    markersize=9,
                    label=f"Pico: {formatar_br(pico['Emissões_Ano'])} ({int(pico['Ano'])})",
                )
                plt.title(f"Evolução Geral das Emissões — {estado}")
                plt.xlabel("Ano")
                plt.ylabel("Emissões (ton CO2e)")
                plt.xticks(serie["Ano"].astype(int), rotation=45)
                aplicar_formato_eixo_br(plt.gca().yaxis)
                plt.grid(True, linestyle="--", alpha=0.5)
                plt.legend()
                plt.tight_layout()
                plt.show()

            case "2":
                ativs = sorted(df_est["Atividade Econômica"].dropna().unique().tolist())
                ativs_sel = selecionar_itens(
                    ativs, "Atividades Econômicas", multiplos=True
                )
                if not ativs_sel:
                    continue
                serie = (
                    df_est[df_est["Atividade Econômica"].isin(ativs_sel)]
                    .groupby(["Ano", "Atividade Econômica"], observed=True)[
                        "Emissões_Ano"
                    ]
                    .sum()
                    .reset_index()
                    .sort_values("Ano")
                )
                if serie.empty:
                    print("Sem dados para as atividades selecionadas.")
                    continue
                if isinstance(serie["Atividade Econômica"].dtype, pd.CategoricalDtype):
                    serie["Atividade Econômica"] = serie[
                        "Atividade Econômica"
                    ].cat.remove_unused_categories()

                plt.figure(figsize=(14, 8))
                sns.lineplot(
                    data=serie,
                    x="Ano",
                    y="Emissões_Ano",
                    hue="Atividade Econômica",
                    marker="o",
                    linewidth=2,
                )
                for ativ in ativs_sel:
                    sub = serie[serie["Atividade Econômica"] == ativ]
                    if sub.empty:
                        continue
                    media_a = sub["Emissões_Ano"].mean()
                    pico_a = sub.loc[sub["Emissões_Ano"].idxmax()]
                    plt.axhline(media_a, linestyle=":", color="orange", alpha=0.4)
                    plt.plot(
                        pico_a["Ano"],
                        pico_a["Emissões_Ano"],
                        "D",
                        color="black",
                        markersize=6,
                        alpha=0.8,
                    )

                plt.title(f"Evolução por Atividade Econômica — {estado}")
                plt.xlabel("Ano")
                plt.ylabel("Emissões (ton CO2e)")
                plt.xticks(sorted(serie["Ano"].astype(int).unique()), rotation=45)
                aplicar_formato_eixo_br(plt.gca().yaxis)
                plt.grid(True, linestyle="--", alpha=0.5)
                plt.legend(
                    title="Atividade Econômica",
                    bbox_to_anchor=(1.02, 1),
                    loc="upper left",
                )
                plt.tight_layout()
                plt.show()

            case "0":
                return
            case _:
                print("Opção inválida.")


def menu_modulo_2(repo: RepositorioDados) -> None:
    """Controla a navegação do Módulo 2 (Estados e Atividade Econômica)."""
    df = repo.obter_seeg_longo()
    while True:
        print("\n=== MÓDULO 2: ESTADOS E ATIVIDADE ECONÔMICA ===")
        print("[1] Visão Geral por Estado (Soma e Média em Milhões)")
        print("[2] Consulta Detalhada (Estado, Setor, Ano, Gás + Describe)")
        print("[3] Gráficos por Estado (Geral e por Atividade Econômica)")
        print("[0] Voltar")
        match ler_entrada("Opção: "):
            case "1":
                m2_visao_geral_estados(df)
            case "2":
                m2_consulta_detalhada_estado(df)
            case "3":
                m2_graficos_estado(df)
            case "0":
                return
            case _:
                print("Opção inválida.")
