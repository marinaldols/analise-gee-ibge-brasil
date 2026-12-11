"""Análise Demográfica e Emissões de GEE — Brasil (SEEG + IBGE).

Ponto de entrada CLI responsável por inicializar as bases de dados e orquestrar
a navegação entre os 4 módulos analíticos.

Autor:
    Marinaldo Laranjeira de Souza (https://github.com/marinaldols)
"""

from __future__ import annotations

from cli_utils import ler_entrada
from config import __author__, configurar_pandas, obter_diretorio_trabalho
from modulos import menu_modulo_1, menu_modulo_2, menu_modulo_3, menu_modulo_4
from repositorio import RepositorioDados


def main() -> None:
    """Inicializa o repositório de dados e executa o menu principal do sistema."""
    configurar_pandas()

    print("=" * 66)
    print("  ANÁLISE DEMOGRÁFICA E EMISSÕES DE GEE — BRASIL (SEEG + IBGE)")
    print(f"  Autor: {__author__}")
    print("=" * 66)

    repo = RepositorioDados(diretorio=obter_diretorio_trabalho())
    print(f"Diretório de trabalho: {repo.diretorio}")

    repo.inicializar_bases(perguntar_atualizacao=True)

    while True:
        print("\n================ MENU PRINCIPAL ================")
        print("[1] Módulo 1 — Demográfico e Per Capita (SEEG + IBGE)")
        print("[2] Módulo 2 — Estados e Atividade Econômica")
        print("[3] Módulo 3 — Setores, Tabelas Dinâmicas (Pivot) e Ranking")
        print("[4] Módulo 4 — Exploração Livre da Base Bruta (Largo)")
        print("[5] Atualizar Bases de Dados da Internet")
        print("[0] Sair")

        match ler_entrada("Escolha uma opção: "):
            case "1":
                menu_modulo_1(repo)
            case "2":
                menu_modulo_2(repo)
            case "3":
                menu_modulo_3(repo)
            case "4":
                menu_modulo_4(repo)
            case "5":
                repo.inicializar_bases(perguntar_atualizacao=True)
            case "0":
                print("Encerrando o sistema. Até a próxima!")
                return
            case _:
                print("Opção inválida. Digite um número entre 0 e 5.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExecução interrompida pelo usuário. Encerrando com segurança.")
    except Exception as erro:
        print(f"\n[ERRO CRÍTICO] {erro}")
