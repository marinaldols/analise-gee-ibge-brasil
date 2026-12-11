"""Configurações globais, constantes e resolução de diretórios do sistema.

Projeto: Análise Demográfica e Emissões de GEE — Brasil (SEEG + IBGE)
Autor: Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

import os
from pathlib import Path
import re

import pandas as pd

__author__ = "github.com/marinaldols"

USER_AGENT: str = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)

URL_POPULACAO: str = (
    "https://cdn3.gnarususercontent.com.br/"
    "2927-pandas-selecao-agrupamento-dados/POP2022_Municipios.xls"
)
URL_EMISSOES: str = (
    "https://cdn3.gnarususercontent.com.br/"
    "2927-pandas-selecao-agrupamento-dados/1-SEEG10_GERAL-BR_UF_2022.10.27-FINAL-SITE.xlsx"
)

ABA_ALVO_SEEG: str = "GEE Estados"
SETORES_PRINCIPAIS: list[str] = [
    "Agropecuária",
    "Energia",
    "Mudança de Uso da Terra e Floresta",
    "Processos Industriais",
    "Resíduos",
]
COLUNAS_CATEGORICAS: list[str] = [
    "Estado",
    "Nível 1 - Setor",
    "Atividade Econômica",
    "Gás",
    "Emissão / Remoção / Bunker",
]
REGEX_ANO: re.Pattern[str] = re.compile(r"^\d{4}$")


def configurar_pandas() -> None:
    """Aplica opções globais de exibição do Pandas para uso interativo no terminal."""
    pd.set_option("display.max_rows", 1000)
    pd.set_option("display.width", 140)


def obter_diretorio_trabalho() -> Path:
    """Resolve o diretório de dados/cache (sobrescrevível via ``GEE_DATA_DIR``)."""
    if custom := os.environ.get("GEE_DATA_DIR"):
        diretorio = Path(custom).expanduser()
        diretorio.mkdir(parents=True, exist_ok=True)
        return diretorio

    desktop = Path.home() / "Desktop"
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
        ) as chave:
            caminho_bruto, _ = winreg.QueryValueEx(chave, "Desktop")
            desktop = Path(os.path.expandvars(caminho_bruto))
    except Exception:
        pass

    diretorio = desktop / "Python_df"
    diretorio.mkdir(parents=True, exist_ok=True)
    return diretorio
