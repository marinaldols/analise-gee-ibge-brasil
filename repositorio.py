"""Camada de dados e ETL das bases SEEG e IBGE com cache isolado e download seguro.

Autor:
    Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import re
import shutil
from typing import Any
import urllib.error
import urllib.request

import pandas as pd

from cli_utils import ler_entrada
from config import (
    ABA_ALVO_SEEG,
    COLUNAS_CATEGORICAS,
    REGEX_ANO,
    URL_EMISSOES,
    URL_POPULACAO,
    USER_AGENT,
)


def limpar_valor_populacao(valor: Any) -> int:
    """Normaliza valores de população do IBGE (int, float ou texto com notas)."""
    if pd.isna(valor):
        return 0
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return int(round(valor))
    texto = re.sub(r"\(.*?\)", "", str(valor)).replace(".", "").strip()
    num = pd.to_numeric(texto, errors="coerce")
    return int(num) if pd.notna(num) else 0


@dataclass
class RepositorioDados:
    """Gerencia download seguro, cache isolado e carregamento sob demanda das bases SEEG e IBGE."""

    diretorio: Path
    _df_seeg_largo: pd.DataFrame | None = field(default=None, init=False, repr=False)
    _df_seeg_longo: pd.DataFrame | None = field(default=None, init=False, repr=False)
    _df_ibge: pd.DataFrame | None = field(default=None, init=False, repr=False)
    _df_combinado: pd.DataFrame | None = field(default=None, init=False, repr=False)

    @property
    def excel_seeg(self) -> Path:
        return self.diretorio / "SEEG10_GERAL-BR.xlsx"

    @property
    def excel_ibge(self) -> Path:
        return self.diretorio / "POP2022_Municipios.xls"

    @property
    def cache_seeg_largo(self) -> Path:
        return self.diretorio / "cache_seeg_largo.csv"

    @property
    def cache_seeg_longo(self) -> Path:
        return self.diretorio / "cache_seeg_longo.csv"

    @property
    def cache_ibge(self) -> Path:
        return self.diretorio / "cache_ibge_uf.csv"

    @staticmethod
    def _baixar_seguro(url: str, destino: Path) -> None:
        """Realiza download via stdlib com validação HTTPS, timeout e escrita atômica."""
        if not url.startswith("https://"):
            raise ValueError(f"URL insegura bloqueada (exige HTTPS): {url}")

        destino.parent.mkdir(parents=True, exist_ok=True)
        temporario = destino.with_suffix(destino.suffix + ".tmp")
        requisicao = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with (
                urllib.request.urlopen(requisicao, timeout=45) as resp,
                open(temporario, "wb") as saida,
            ):
                shutil.copyfileobj(resp, saida)
            temporario.replace(destino)
        except Exception:
            temporario.unlink(missing_ok=True)
            raise

    @staticmethod
    def _encontrar_aba(caminho: Path, alvo: str) -> str:
        """Localiza o nome real da aba no Excel ignorando caixa e espaços."""
        with pd.ExcelFile(caminho) as xl:
            abas = xl.sheet_names
        alvo_limpo = alvo.lower().replace(" ", "")
        for aba in abas:
            if alvo_limpo in aba.lower().replace(" ", ""):
                return aba
        return abas[0]

    @staticmethod
    def _cache_valido(cache: Path, origem: Path) -> bool:
        """Verifica se o CSV de cache existe e está atualizado em relação ao Excel de origem."""
        return (
            cache.exists()
            and origem.exists()
            and cache.stat().st_mtime >= origem.stat().st_mtime
        )

    def _invalidar_caches(self, arquivos: list[Path]) -> None:
        """Remove caches em disco e limpa instâncias em memória após atualização de base."""
        for arq in arquivos:
            arq.unlink(missing_ok=True)
        self._df_seeg_largo = None
        self._df_seeg_longo = None
        self._df_ibge = None
        self._df_combinado = None

    def gerenciar_arquivo(
        self,
        url: str,
        destino: Path,
        caches_dependentes: list[Path],
        perguntar_atualizacao: bool = True,
    ) -> None:
        """Garante a presença do arquivo local e oferece atualização com backup automático."""
        if destino.exists():
            if not perguntar_atualizacao:
                return
            resp = ler_entrada(
                f"\nO arquivo '{destino.name}' já existe. Deseja atualizar da internet? (s/n): "
            ).lower()
            if resp not in {"s", "sim"}:
                print(f"Mantendo '{destino.name}' existente.")
                return
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup = destino.with_name(f"{destino.stem}_{ts}{destino.suffix}")
            shutil.copy2(destino, backup)
            print(f"Backup preservado em: {backup.name}")

        print(f"Baixando '{destino.name}'...")
        try:
            self._baixar_seguro(url, destino)
            self._invalidar_caches(caches_dependentes)
            print(f"'{destino.name}' salvo com sucesso.")
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as erro:
            raise RuntimeError(f"Falha ao baixar '{destino.name}': {erro}") from erro

    def inicializar_bases(self, perguntar_atualizacao: bool = True) -> None:
        """Verifica e atualiza as planilhas SEEG e IBGE."""
        self.gerenciar_arquivo(
            URL_EMISSOES,
            self.excel_seeg,
            [self.cache_seeg_largo, self.cache_seeg_longo],
            perguntar_atualizacao=perguntar_atualizacao,
        )
        self.gerenciar_arquivo(
            URL_POPULACAO,
            self.excel_ibge,
            [self.cache_ibge],
            perguntar_atualizacao=perguntar_atualizacao,
        )

    def obter_seeg_largo(self) -> pd.DataFrame:
        """Carrega a base SEEG no formato largo original, removendo registros de Bunker."""
        if self._df_seeg_largo is not None:
            return self._df_seeg_largo

        if self._cache_valido(self.cache_seeg_largo, self.excel_seeg):
            print(f"Carregando SEEG (largo) do cache: {self.cache_seeg_largo.name}")
            self._df_seeg_largo = pd.read_csv(self.cache_seeg_largo, low_memory=False)
            return self._df_seeg_largo

        print("Processando Excel SEEG (formato largo)...")
        try:
            aba = self._encontrar_aba(self.excel_seeg, ABA_ALVO_SEEG)
            df = pd.read_excel(self.excel_seeg, sheet_name=aba, engine="openpyxl")
            df.columns = df.columns.astype(str)
            colunas_vazias = [
                c for c in df.columns if c.startswith("Unnamed:") and df[c].isna().all()
            ]
            if colunas_vazias:
                df = df.drop(columns=colunas_vazias)
        except ImportError as erro:
            raise RuntimeError(
                "Instale 'openpyxl' para ler arquivos .xlsx (pip install openpyxl)."
            ) from erro

        if "Emissão / Remoção / Bunker" in df.columns:
            df = df[
                df["Emissão / Remoção / Bunker"].astype(str).str.strip().str.lower()
                != "bunker"
            ]
        if "Estado" in df.columns:
            df["Estado"] = df["Estado"].where(
                df["Estado"].isna(), df["Estado"].astype(str).str.strip()
            )

        df.to_csv(self.cache_seeg_largo, index=False)
        self._df_seeg_largo = df
        return df

    def obter_seeg_longo(self) -> pd.DataFrame:
        """Transforma e carrega a base SEEG em formato longo (melt) com tipos otimizados."""
        if self._df_seeg_longo is not None:
            return self._df_seeg_longo

        if self._cache_valido(self.cache_seeg_longo, self.excel_seeg):
            print(f"Carregando SEEG (longo) do cache: {self.cache_seeg_longo.name}")
            df = pd.read_csv(self.cache_seeg_longo, low_memory=False)
            df["Ano"] = pd.to_numeric(df["Ano"], errors="coerce").astype("Int64")
            df["Emissões_Ano"] = pd.to_numeric(df["Emissões_Ano"], errors="coerce")
            for col in COLUNAS_CATEGORICAS:
                if col in df.columns:
                    df[col] = df[col].astype("category")
            self._df_seeg_longo = df
            return df

        print("Transformando SEEG para formato longo (melt)...")
        df_largo = self.obter_seeg_largo()
        colunas_ano = [c for c in df_largo.columns if REGEX_ANO.match(str(c))]
        if not colunas_ano:
            raise ValueError("Nenhuma coluna de ano (AAAA) encontrada no arquivo SEEG.")

        id_vars = [c for c in COLUNAS_CATEGORICAS if c in df_largo.columns]
        df_longo = df_largo.melt(
            id_vars=id_vars,
            value_vars=colunas_ano,
            var_name="Ano",
            value_name="Emissões_Ano",
        )
        df_longo["Ano"] = pd.to_numeric(df_longo["Ano"], errors="coerce").astype(
            "Int64"
        )
        df_longo["Emissões_Ano"] = pd.to_numeric(
            df_longo["Emissões_Ano"], errors="coerce"
        )

        obrigatorias = [
            c
            for c in [
                "Ano",
                "Emissões_Ano",
                "Estado",
                "Nível 1 - Setor",
                "Atividade Econômica",
                "Gás",
            ]
            if c in df_longo.columns
        ]
        antes = len(df_longo)
        df_longo = df_longo.dropna(subset=obrigatorias).copy()
        removidas = antes - len(df_longo)
        if removidas:
            print(f"Removidas {removidas} linhas com nulos essenciais.")

        for col in COLUNAS_CATEGORICAS:
            if col in df_longo.columns:
                df_longo[col] = df_longo[col].astype("category")

        df_longo.to_csv(self.cache_seeg_longo, index=False)
        self._df_seeg_longo = df_longo
        return df_longo

    def obter_ibge_uf(self) -> pd.DataFrame:
        """Carrega, limpa e agrega a população municipal do IBGE por UF."""
        if self._df_ibge is not None:
            return self._df_ibge

        if self._cache_valido(self.cache_ibge, self.excel_ibge):
            print(f"Carregando população IBGE do cache: {self.cache_ibge.name}")
            self._df_ibge = pd.read_csv(self.cache_ibge)
            return self._df_ibge

        print("Processando planilha IBGE (.xls)...")
        try:
            amostra_cab = pd.read_excel(self.excel_ibge, header=None, nrows=10)
            linha_cabecalho = 0
            for idx, linha in amostra_cab.iterrows():
                celulas = {str(v).strip().upper() for v in linha.dropna().tolist()}
                if {"UF", "POPULAÇÃO"}.issubset(celulas):
                    linha_cabecalho = int(idx)
                    break
            df_pop = pd.read_excel(self.excel_ibge, skiprows=linha_cabecalho)
        except ImportError as erro:
            raise RuntimeError(
                "Instale 'xlrd' para ler arquivos .xls (pip install xlrd)."
            ) from erro

        df_pop = df_pop.dropna(subset=["UF", "POPULAÇÃO"]).copy()
        df_pop["UF"] = df_pop["UF"].astype(str).str.strip()
        df_pop["POPULAÇÃO"] = (
            df_pop["POPULAÇÃO"].map(limpar_valor_populacao).astype("int64")
        )
        df_uf = df_pop.groupby(["UF", "COD. UF"], as_index=False)["POPULAÇÃO"].sum()
        df_uf["COD. UF"] = (
            pd.to_numeric(df_uf["COD. UF"], errors="coerce").fillna(0).astype("int64")
        )

        df_uf.to_csv(self.cache_ibge, index=False)
        self._df_ibge = df_uf
        return df_uf

    def obter_combinado_uf(self) -> pd.DataFrame:
        """Cruza IBGE e SEEG por UF calculando emissões totais e per capita."""
        if self._df_combinado is not None:
            return self._df_combinado

        df_pop = self.obter_ibge_uf()
        df_largo = self.obter_seeg_largo()
        colunas_ano = [c for c in df_largo.columns if REGEX_ANO.match(str(c))]

        df_em = df_largo.groupby("Estado", as_index=False)[colunas_ano].sum(
            numeric_only=True
        )
        df_em = df_em.rename(columns={c: str(c) for c in colunas_ano})
        anos_str = [str(c) for c in colunas_ano]

        df_comb = pd.merge(
            df_pop, df_em, left_on="UF", right_on="Estado", how="inner"
        ).drop(columns=["Estado"])
        df_comb["EMISSÕES_TOTAIS"] = df_comb[anos_str].sum(axis=1)
        df_comb["EMISSÕES_PER_CAPITA"] = (
            df_comb["EMISSÕES_TOTAIS"]
            .div(df_comb["POPULAÇÃO"].where(df_comb["POPULAÇÃO"] > 0))
            .fillna(0.0)
        )

        self._df_combinado = df_comb
        return df_comb
