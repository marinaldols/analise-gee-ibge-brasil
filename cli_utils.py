"""Utilitários de formatação PT-BR, seleção interativa no CLI, paginação e gráficos.

Autor:
    Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

from typing import Any

import matplotlib.ticker as mticker
import pandas as pd


def formatar_br(valor: Any, casas: int = 2) -> str:
    """Formata números no padrão brasileiro (ex.: ``1.234.567,89``)."""
    if pd.isna(valor):
        return "NaN"
    try:
        texto = f"{float(valor):,.{casas}f}"
        return texto.translate(str.maketrans({",": ".", ".": ","}))
    except (ValueError, TypeError):
        return str(valor)


def ler_entrada(mensagem: str) -> str:
    """Realiza leitura padronizada de texto no terminal."""
    return input(mensagem).strip()


def listar_opcoes(opcoes: list[Any], titulo: str, colunas: int = 1) -> None:
    """Exibe opções numeradas a partir de 1 em formato de lista ou grade."""
    print(f"\n--- {titulo} ---")
    for idx, item in enumerate(opcoes, start=1):
        if colunas > 1:
            fim = "\n" if idx % colunas == 0 else "\t"
            print(f"[{idx}] {item}", end=fim)
        else:
            print(f"[{idx}] {item}")
    if colunas > 1 and len(opcoes) % colunas != 0:
        print()


def selecionar_itens(
    opcoes: list[Any],
    titulo: str,
    multiplos: bool = True,
    permitir_todos_vazio: bool = True,
    colunas: int = 1,
) -> list[Any]:
    """Seleção interativa padronizada (base 1) com validação de intervalo e tipo."""
    if not opcoes:
        print(f"Nenhum item disponível para {titulo}.")
        return []

    listar_opcoes(opcoes, titulo, colunas=colunas)
    dica_vazio = (
        " ou ENTER para todos"
        if (multiplos and permitir_todos_vazio)
        else " (ENTER cancela)"
    )
    dica_qtd = "separados por vírgula" if multiplos else "APENAS UM"
    entrada = ler_entrada(f"Digite o(s) número(s) ({dica_qtd}){dica_vazio}: ")

    if not entrada:
        return list(opcoes) if (multiplos and permitir_todos_vazio) else []

    selecionados: list[Any] = []
    vistos: set[int] = set()

    for parte in entrada.split(","):
        parte = parte.strip()
        if not parte:
            continue
        if not parte.isdigit():
            print(f"Aviso: '{parte}' ignorado (não é número inteiro).")
            continue
        idx = int(parte) - 1
        if 0 <= idx < len(opcoes):
            if idx not in vistos:
                vistos.add(idx)
                selecionados.append(opcoes[idx])
        else:
            print(f"Aviso: índice {parte} fora do intervalo (1 a {len(opcoes)}).")

    if not selecionados:
        print("Nenhum item válido selecionado.")
        return []
    if not multiplos and len(selecionados) > 1:
        print("Apenas um item é permitido nesta opção.")
        return []
    return selecionados


def selecionar_anos(anos_disponiveis: list[int]) -> list[int]:
    """Seleciona anos por valores literais, intervalos ou índices base 1.

    Aceita valores literais (``2010,2015``), intervalos literais (``2010:2020``),
    índices base 1 (``1,3`` ou ``1:5``) ou ``ENTER`` para todos os anos.
    """
    if not anos_disponiveis:
        return []

    listar_opcoes(anos_disponiveis, "Anos disponíveis", colunas=6)
    entrada = ler_entrada(
        "Anos ou índices (ex: 2010,2015 | 2010:2020 | 1:5 | ENTER para todos): "
    )
    if not entrada:
        return list(anos_disponiveis)

    selecionados: set[int] = set()
    min_ano, max_ano = min(anos_disponiveis), max(anos_disponiveis)
    set_anos = set(anos_disponiveis)

    for parte in entrada.split(","):
        parte = parte.strip()
        if not parte:
            continue
        if ":" in parte:
            pedacos = parte.split(":", maxsplit=1)
            if not (pedacos[0].strip().isdigit() and pedacos[1].strip().isdigit()):
                print(f"Aviso: intervalo inválido '{parte}' ignorado.")
                continue
            ini, fim = int(pedacos[0].strip()), int(pedacos[1].strip())
            if ini > fim:
                ini, fim = fim, ini

            if 1 <= ini <= len(anos_disponiveis) and 1 <= fim <= len(
                anos_disponiveis
            ):
                selecionados.update(anos_disponiveis[ini - 1 : fim])
            elif ini <= max_ano and fim >= min_ano:
                selecionados.update(a for a in anos_disponiveis if ini <= a <= fim)
            else:
                print(f"Aviso: intervalo '{parte}' fora dos limites.")
        elif parte.isdigit():
            val = int(parte)
            if val in set_anos:
                selecionados.add(val)
            elif 1 <= val <= len(anos_disponiveis):
                selecionados.add(anos_disponiveis[val - 1])
            else:
                print(f"Aviso: valor '{parte}' fora dos limites.")
        else:
            print(f"Aviso: entrada '{parte}' ignorada.")

    if not selecionados:
        print("Nenhum ano válido selecionado.")
    return sorted(selecionados)


def exibir_paginado(
    df: pd.DataFrame, coluna_ordenacao: str | None = "Emissões_Ano"
) -> None:
    """Exibe DataFrame com paginação flexível no terminal e formatação PT-BR."""
    total = len(df)
    if total == 0:
        print("Nenhum registro encontrado para exibição.")
        return

    df_ord = (
        df.sort_values(by=coluna_ordenacao, ascending=False)
        if coluna_ordenacao and coluna_ordenacao in df.columns
        else df
    )

    while True:
        entrada = ler_entrada(
            f"\nTotal: {total} linhas. Digite ENTER (100 linhas), N, ou inicio:fim (ex: 1:50) [0 volta]: "
        )
        if entrada == "0":
            return

        inicio, fim = 0, min(100, total)
        try:
            if not entrada:
                pass
            elif ":" in entrada:
                p_ini, p_fim = entrada.split(":", maxsplit=1)
                inicio = int(p_ini.strip()) - 1 if p_ini.strip() else 0
                fim = int(p_fim.strip()) if p_fim.strip() else total
            else:
                n = int(entrada)
                if n <= 0:
                    print("Informe um número maior que zero.")
                    continue
                fim = min(n, total)
        except ValueError:
            print("Formato inválido. Use um número inteiro ou 'inicio:fim'.")
            continue

        if not (0 <= inicio < total and inicio < fim):
            print(f"Intervalo inválido (use entre 1 e {total}).")
            continue

        fim = min(fim, total)
        trecho = df_ord.iloc[inicio:fim].copy()
        if "Emissões_Ano" in trecho.columns:
            trecho["Emissões_Ano"] = trecho["Emissões_Ano"].apply(formatar_br)

        print(f"\n--- Exibindo linhas {inicio + 1} a {fim} de {total} ---")
        print(trecho.to_string(index=False))
        return


def aplicar_formato_eixo_br(eixo: Any, casas: int = 0) -> None:
    """Aplica formatação numérica PT-BR a um eixo Matplotlib."""
    eixo.set_major_formatter(mticker.FuncFormatter(lambda v, _: formatar_br(v, casas)))


def exibir_tabela_dinamica(
    df: pd.DataFrame, indices: list[str], coluna_pivot: str, valor: str = "Emissões_Ano"
) -> None:
    """Gera e imprime tabela dinâmica (pivot) removendo linhas zeradas."""
    if df.empty:
        print("Sem dados para gerar a tabela resumo.")
        return

    temp = df.copy()
    if isinstance(temp[coluna_pivot].dtype, pd.CategoricalDtype):
        temp[coluna_pivot] = temp[coluna_pivot].cat.remove_unused_categories()

    pivot = temp.pivot_table(
        index=indices,
        columns=coluna_pivot,
        values=valor,
        aggfunc="sum",
        fill_value=0,
        observed=True,
    )
    pivot = pivot.loc[(pivot != 0).any(axis=1)]
    if pivot.empty:
        print("Nenhum dado com emissões diferentes de zero.")
        return

    print("\n--- Tabela Resumo Cruzada (Pivot) ---")
    formatado = pivot.map(lambda x: formatar_br(x, 2))
    with pd.option_context(
        "display.max_rows", None, "display.max_columns", None, "display.width", 1000
    ):
        print(formatado.to_string())
