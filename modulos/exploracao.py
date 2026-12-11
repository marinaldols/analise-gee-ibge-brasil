"""Módulo 4: Exploração Livre da Base Bruta (Formato Largo).

Autor:
    Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

import pandas as pd

from cli_utils import (
    exibir_paginado,
    formatar_br,
    ler_entrada,
    selecionar_anos,
    selecionar_itens,
)
from config import REGEX_ANO
from repositorio import RepositorioDados


def m4_selecionar_colunas(df: pd.DataFrame) -> None:
    """Permite inspecionar dimensões e visualizar colunas escolhidas da base larga."""
    print(f"\nDimensões: {df.shape[0]} linhas x {df.shape[1]} colunas")
    rotulos = [f"{col} ({df[col].dtype})" for col in df.columns]
    sel = selecionar_itens(rotulos, "Colunas disponíveis", multiplos=True)
    if not sel:
        return
    cols_escolhidas = [item.rsplit(" (", maxsplit=1)[0] for item in sel]
    exibir_paginado(df[cols_escolhidas], coluna_ordenacao=None)


def m4_filtro_avancado(df: pd.DataFrame) -> None:
    """Aplica filtros encadeados em múltiplas colunas escolhidas interativamente."""
    cols = df.columns.tolist()
    cols_sel = selecionar_itens(
        cols, "Colunas para aplicar filtro", multiplos=True, permitir_todos_vazio=False
    )
    if not cols_sel:
        return

    filtrado = df
    for col in cols_sel:
        unicos = sorted(filtrado[col].dropna().unique().tolist(), key=str)
        if not unicos:
            print(f"Sem valores únicos em '{col}'. Pulando.")
            continue
        vals_sel = selecionar_itens(unicos, f"Valores para '{col}'", multiplos=True)
        if vals_sel:
            filtrado = filtrado[filtrado[col].isin(vals_sel)]

    exibir_paginado(filtrado, coluna_ordenacao=None)


def m4_estatisticas_anos(df: pd.DataFrame) -> None:
    """Calcula estatísticas descritivas por ano com filtros opcionais de coluna e estado."""
    anos = sorted(int(c) for c in df.columns if REGEX_ANO.match(str(c)))
    anos_sel = selecionar_anos(anos)
    if not anos_sel:
        return

    filtrado = df
    cols_texto = [c for c in df.columns if not REGEX_ANO.match(str(c))]
    col_ativ = selecionar_itens(
        cols_texto,
        "Coluna opcional para filtro (ENTER para pular)",
        multiplos=False,
        permitir_todos_vazio=False,
    )
    if col_ativ:
        unicos = sorted(filtrado[col_ativ[0]].dropna().unique().tolist(), key=str)
        vals = selecionar_itens(unicos, f"Valores de '{col_ativ[0]}'", multiplos=True)
        if vals:
            filtrado = filtrado[filtrado[col_ativ[0]].isin(vals)]

    if "Estado" in filtrado.columns:
        estados = sorted(filtrado["Estado"].dropna().unique().tolist())
        est_sel = selecionar_itens(
            estados, "Filtrar por Estado (ENTER para todos)", multiplos=True, colunas=5
        )
        if est_sel:
            filtrado = filtrado[filtrado["Estado"].isin(est_sel)]

    if filtrado.empty:
        print("Nenhum dado encontrado com os filtros aplicados.")
        return

    mapa_colunas = {int(c): c for c in df.columns if REGEX_ANO.match(str(c))}
    cols_alvo = [mapa_colunas[a] for a in anos_sel]
    numerico = (
        filtrado[cols_alvo].apply(pd.to_numeric, errors="coerce").dropna(how="all")
    )

    if numerico.empty:
        print("Sem valores numéricos válidos para estatísticas.")
        return

    resumo = numerico.describe()
    resumo_fmt = resumo.astype(object)
    for linha_idx in resumo.index:
        casas = 0 if linha_idx == "count" else 2
        resumo_fmt.loc[linha_idx] = resumo.loc[linha_idx].apply(
            lambda x, c=casas: formatar_br(x, c) if pd.notna(x) else ""
        )
    print("\n--- Estatísticas Descritivas por Ano ---")
    print(resumo_fmt.to_string())


def menu_modulo_4(repo: RepositorioDados) -> None:
    """Controla a navegação do Módulo 4 (Exploração Livre da Base Bruta)."""
    df = repo.obter_seeg_largo()
    while True:
        print("\n=== MÓDULO 4: EXPLORAÇÃO LIVRE DA BASE BRUTA (LARGO) ===")
        print("[1] Visualizar / Selecionar Colunas Específicas")
        print("[2] Filtro Avançado Multi-Coluna")
        print("[3] Estatísticas Descritivas por Anos, Atividade e Estado")
        print("[0] Voltar")
        match ler_entrada("Opção: "):
            case "1":
                m4_selecionar_colunas(df)
            case "2":
                m4_filtro_avancado(df)
            case "3":
                m4_estatisticas_anos(df)
            case "0":
                return
            case _:
                print("Opção inválida.")
