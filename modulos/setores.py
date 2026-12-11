"""Módulo 3: Setores, Tabelas Dinâmicas (Pivot) e Ranking Anual.

Autor:
    Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from cli_utils import (
    aplicar_formato_eixo_br,
    exibir_paginado,
    exibir_tabela_dinamica,
    formatar_br,
    ler_entrada,
    listar_opcoes,
    selecionar_anos,
    selecionar_itens,
)
from config import SETORES_PRINCIPAIS
from repositorio import RepositorioDados


def m3_validade_e_setores(df: pd.DataFrame) -> None:
    """Exibe indicadores de integridade da base longa e lista os setores disponíveis."""
    total = len(df)
    validas = int(df["Emissões_Ano"].notna().sum())
    perc = (validas / total * 100) if total else 0.0
    print("\n--- Estatísticas de Validade da Base Longa ---")
    print(
        f"Total: {formatar_br(total, 0)} | Válidas: {formatar_br(validas, 0)} ({formatar_br(perc)}%)"
    )
    setores = sorted(df["Nível 1 - Setor"].dropna().unique().tolist())
    listar_opcoes(setores, "Grupos de Setores (Nível 1)")


def m3_consulta_setorial_pivot(df: pd.DataFrame, incluir_gas: bool) -> None:
    """Executa consulta setorial com opção de visualização paginada ou tabela dinâmica."""
    atual = df
    filtros = [
        ("Nível 1 - Setor", "Setores"),
        ("Atividade Econômica", "Atividades Econômicas"),
    ]
    if incluir_gas:
        filtros.append(("Gás", "Gases"))

    for col, titulo in filtros:
        opcoes = sorted(atual[col].dropna().unique().tolist())
        sel = selecionar_itens(opcoes, titulo, multiplos=True)
        if not sel:
            return
        atual = atual[atual[col].isin(sel)]

    anos = sorted(atual["Ano"].dropna().astype(int).unique().tolist())
    anos_sel = selecionar_anos(anos)
    if not anos_sel:
        return
    atual = atual[atual["Ano"].isin(anos_sel)].dropna(subset=["Emissões_Ano"])

    if atual.empty:
        print("Nenhum dado encontrado.")
        return

    print("\n--- Estatísticas Descritivas da Seleção ---")
    desc = atual["Emissões_Ano"].describe()
    for k, v in desc.items():
        print(f"  {k:<6}: {formatar_br(v, 0 if k == 'count' else 2)}")

    modo = ler_entrada(
        "\nVisualizar como (D)etalhes paginados ou (R)esumo Pivot? "
    ).upper()
    if modo == "D":
        exibir_paginado(atual, coluna_ordenacao="Emissões_Ano")
    elif modo == "R":
        if incluir_gas:
            tipo = ler_entrada("Pivot por (A)no ou por (G)ás? ").upper()
            if tipo == "G":
                exibir_tabela_dinamica(
                    atual[atual["Emissões_Ano"] != 0],
                    ["Nível 1 - Setor", "Atividade Econômica", "Ano"],
                    "Gás",
                )
            else:
                exibir_tabela_dinamica(
                    atual, ["Nível 1 - Setor", "Atividade Econômica", "Gás"], "Ano"
                )
        else:
            exibir_tabela_dinamica(
                atual, ["Nível 1 - Setor", "Atividade Econômica"], "Ano"
            )


def m3_grafico_evolucao_setor(df: pd.DataFrame) -> None:
    """Plota evolução histórica de um setor destacando pico, média e mínimo."""
    setores = sorted(df["Nível 1 - Setor"].dropna().unique().tolist())
    sel = selecionar_itens(
        setores, "Selecione UM Setor", multiplos=False, permitir_todos_vazio=False
    )
    if not sel:
        return
    setor = sel[0]

    serie = (
        df[df["Nível 1 - Setor"] == setor]
        .groupby("Ano", observed=True)["Emissões_Ano"]
        .sum()
        .reset_index()
        .sort_values("Ano")
    )
    if serie.empty:
        print("Sem dados para este setor.")
        return

    pico = serie.loc[serie["Emissões_Ano"].idxmax()]
    minimo = serie.loc[serie["Emissões_Ano"].idxmin()]
    media = serie["Emissões_Ano"].mean()

    plt.figure(figsize=(14, 7))
    sns.lineplot(
        data=serie, x="Ano", y="Emissões_Ano", marker="o", color="blue", linewidth=2
    )
    plt.plot(
        pico["Ano"],
        pico["Emissões_Ano"],
        "o",
        color="black",
        markersize=9,
        label=f"Pico: {formatar_br(pico['Emissões_Ano'])} ({int(pico['Ano'])})",
    )
    plt.axhline(
        media, color="orange", linestyle="--", label=f"Média: {formatar_br(media)}"
    )
    plt.plot(
        minimo["Ano"],
        minimo["Emissões_Ano"],
        "o",
        color="green",
        markersize=9,
        label=f"Mínimo: {formatar_br(minimo['Emissões_Ano'])} ({int(minimo['Ano'])})",
    )
    plt.title(f"Evolução Histórica — Setor: {setor}")
    plt.xlabel("Ano")
    plt.ylabel("Emissões (ton CO2e)")
    plt.xticks(serie["Ano"].astype(int), rotation=45)
    aplicar_formato_eixo_br(plt.gca().yaxis)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.show()


def m3_grafico_ranking_setores_ano(df: pd.DataFrame) -> None:
    """Plota gráfico de barras horizontais dos principais setores em um ano com %."""
    anos = sorted(df["Ano"].dropna().astype(int).unique().tolist())
    sel = selecionar_itens(
        anos, "Selecione UM Ano", multiplos=False, permitir_todos_vazio=False, colunas=6
    )
    if not sel:
        return
    ano = sel[0]

    filtrado = df[(df["Ano"] == ano) & (df["Nível 1 - Setor"].isin(SETORES_PRINCIPAIS))]
    resumo = (
        filtrado.groupby("Nível 1 - Setor", observed=False)["Emissões_Ano"]
        .sum()
        .reindex(SETORES_PRINCIPAIS, fill_value=0.0)
        .reset_index()
        .sort_values(by="Emissões_Ano", ascending=False)
        .reset_index(drop=True)
    )

    total_base = resumo.loc[resumo["Emissões_Ano"] > 0, "Emissões_Ano"].sum()
    if total_base == 0:
        total_base = resumo["Emissões_Ano"].abs().sum()
    if total_base == 0:
        print(f"Total de emissões para {ano} é zero.")
        return

    resumo["Porcentagem"] = resumo["Emissões_Ano"] / total_base * 100
    deslocamento = max(resumo["Emissões_Ano"].abs().max() * 0.01, 1.0)

    plt.figure(figsize=(12, 7))
    sns.barplot(
        data=resumo,
        x="Emissões_Ano",
        y="Nível 1 - Setor",
        hue="Nível 1 - Setor",
        palette="viridis",
        legend=False,
    )
    for pos_y, linha in resumo.iterrows():
        valor = float(linha["Emissões_Ano"])
        pos_x = valor + deslocamento if valor >= 0 else valor - deslocamento
        alinhamento = "left" if valor >= 0 else "right"
        plt.text(
            pos_x,
            pos_y,
            f"{formatar_br(linha['Porcentagem'], 1)}%",
            color="black",
            ha=alinhamento,
            va="center",
            fontweight="bold",
        )

    plt.title(f"Emissões por Setor (Principais) — Ano {ano}")
    plt.xlabel("Emissões (ton CO2e)")
    plt.ylabel("Setor")
    aplicar_formato_eixo_br(plt.gca().xaxis)
    plt.grid(axis="x", linestyle="--", alpha=0.6)
    plt.tight_layout()
    plt.show()


def menu_modulo_3(repo: RepositorioDados) -> None:
    """Controla a navegação do Módulo 3 (Setores, Pivot e Ranking Anual)."""
    df = repo.obter_seeg_longo()
    while True:
        print("\n=== MÓDULO 3: SETORES, TABELAS DINÂMICAS (PIVOT) E RANKING ===")
        print("[1] Ver Setores (Nível 1) e Validade da Base")
        print("[2] Consulta por Setor e Atividade (Paginação ou Pivot por Ano)")
        print("[3] Consulta Completa (Setor, Atividade, Gás, Ano + Pivot)")
        print("[4] Gráfico de Evolução por Setor (Pico, Média e Mínimo)")
        print("[5] Gráfico de Ranking dos Principais Setores em um Ano (%)")
        print("[0] Voltar")
        match ler_entrada("Opção: "):
            case "1":
                m3_validade_e_setores(df)
            case "2":
                m3_consulta_setorial_pivot(df, incluir_gas=False)
            case "3":
                m3_consulta_setorial_pivot(df, incluir_gas=True)
            case "4":
                m3_grafico_evolucao_setor(df)
            case "5":
                m3_grafico_ranking_setores_ano(df)
            case "0":
                return
            case _:
                print("Opção inválida.")
