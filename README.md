# Análise Demográfica e Emissões de GEE — Brasil (SEEG + IBGE)

Sistema interativo modular em **Python**, **Pandas**, **Matplotlib** e **Seaborn** que cruza as bases públicas do **SEEG (Sistema de Estimativas de Emissões e Remoções de Gases de Efeito Estufa)** e do **IBGE (Prévia do Censo Demográfico 2022)** para análise histórica, setorial, estadual e per capita das emissões de gases de efeito estufa no Brasil.

## Sobre o Projeto

Este repositório consolida um conjunto de análises ambientais e demográficas em uma aplicação CLI unificada com arquitetura modular:

- **Download seguro e cache inteligente (`repositorio.py`):** validação estrita de URLs HTTPS, escrita atômica (`.tmp` + substituição), backup com timestamp antes de atualizar planilhas e caches CSV isolados (SEEG largo, SEEG longo após `melt` e população IBGE agregada por UF) com invalidação automática baseada em `mtime`.
- **Limpeza robusta das bases reais:** detecção automática do cabeçalho real do `POP2022_Municipios.xls`, tratamento seguro de notas judiciais `(1)..(30)` e valores numéricos/decimais na população municipal, remoção de registros `Bunker` e descarte de colunas vazias do `.xlsx` do SEEG.
- **Quatro módulos analíticos desacoplados (`modulos/`):** navegação interativa com seleção flexível de UFs, setores, gases e intervalos de anos (por índice ou ano literal), tabelas dinâmicas (`pivot_table`), paginação no terminal em padrão PT-BR e gráficos comparativos.

## Arquitetura do Projeto

```text
analise-gee-ibge-brasil/
├── main.py                      # Ponto de entrada e menu principal CLI
├── config.py                    # Constantes, URLs HTTPS, regex e diretório de dados (GEE_DATA_DIR)
├── cli_utils.py                 # Formatação PT-BR, seletores interativos, paginação e helpers de pivot/gráfico
├── repositorio.py               # RepositorioDados: download atômico, cache isolado e ETL SEEG + IBGE
├── modulos/
│   ├── __init__.py              # Exportação dos menus dos 4 módulos analíticos
│   ├── demografico.py           # Módulo 1 — Demográfico e Per Capita (SEEG + IBGE)
│   ├── estados.py               # Módulo 2 — Estados e Atividade Econômica
│   ├── setores.py               # Módulo 3 — Setores, Tabelas Dinâmicas (Pivot) e Ranking Anual
│   └── exploracao.py            # Módulo 4 — Exploração Livre da Base Bruta (Formato Largo)
├── tests/
│   └── test_analise_gee.py      # Suíte de testes unitários offline (unittest)
├── requirements.txt             # Dependências diretas do projeto
└── .gitignore                   # Exclusões de ambiente, IDE, planilhas baixadas e caches
```

## Módulos Disponíveis

1. **Módulo 1 — Demográfico e Per Capita (SEEG + IBGE):** ranking das 27 UFs por população, emissões totais (em milhões), emissão per capita, participação percentual, consulta detalhada `UF × Ano` e gráfico comparativo de evolução entre UFs.
2. **Módulo 2 — Estados e Atividade Econômica:** soma e média por estado, filtros encadeados (`Estado → Setor → Ano → Gás`) com estatísticas descritivas (`describe`) e gráficos de evolução geral e por atividade econômica com destaque de média e pico.
3. **Módulo 3 — Setores, Tabelas Dinâmicas (Pivot) e Ranking Anual:** integridade da base longa, consultas setoriais com paginação ou tabela dinâmica por Ano/Gás, evolução histórica por setor (pico, média e mínimo) e gráfico de ranking percentual dos 5 setores principais em um ano.
4. **Módulo 4 — Exploração Livre da Base Bruta (Largo):** seleção livre de colunas, filtro avançado multi-coluna e estatísticas descritivas por ano com filtros opcionais.

## Requisitos

- **Python 3.12+**
- Dependências em `requirements.txt`: `pandas`, `matplotlib`, `seaborn`, `openpyxl`, `xlrd`

## Instalação e Execução

1. Clone o repositório e acesse a pasta do projeto:

```bash
git clone https://github.com/marinaldols/analise-gee-ibge-brasil.git
cd analise-gee-ibge-brasil
```

2. Crie e ative um ambiente virtual (recomendado):

```bash
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
source .venv/bin/activate
```

3. Instale as dependências:

```bash
pip install -r requirements.txt
```

4. Execute o sistema:

```bash
python main.py
```

Na primeira execução, o sistema baixa automaticamente as planilhas públicas do SEEG e do IBGE para `Desktop/Python_df` (ou para o caminho definido na variável de ambiente `GEE_DATA_DIR`) e gera os caches locais para acelerar execuções seguintes.

## Testes Unitários

A suíte usa `unittest` da biblioteca padrão e executa 100% offline (com DataFrames sintéticos e backend Matplotlib `Agg`):

```bash
python -m unittest discover -s tests -v
```

## Fontes de Dados

- **SEEG 10 (GEE Estados):** estimativas históricas de emissões e remoções de gases de efeito estufa por UF, setor, atividade econômica e gás.
- **IBGE (POP2022_Municipios):** prévia populacional por município (Censo Demográfico 2022), agregada por UF.

## Autor

**Marinaldo Laranjeira de Souza** — [github.com/marinaldols](https://github.com/marinaldols)
