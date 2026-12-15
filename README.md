# Data Warehouse Bancário — SQLite + SQL + dashboard React

Pipeline ELT que transforma CSVs brutos de um banco (clientes, contas, transações)
em um star schema validado e numa camada gold pronta para BI (dashboard React incluso; as views `vw_*` também servem ao Power BI).
Ele **só publica o banco se todos os testes de qualidade passarem**.

**Demo:** [projetofinanceirodata.netlify.app](https://projetofinanceirodata.netlify.app/) (dashboard com as 79 mil transações sintéticas)

```
data/raw/*.csv ──► staging (stg_*, TEXT) ──► core (dim_* / fato_*) ──► gold (vw_*)
                         │                          │                      │
                    contrato de              quarentena com           9 testes SQL
                     colunas               motivo (rej_registros)    (quality gate)
                                                                           │
                                               build/banco_dw.db ◄── publicação atômica
```

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -e ".[dev]"

banco-dw gerar      # (opcional) regenera data/raw com a base sintética, seed 42
banco-dw build      # constrói, valida e publica build/banco_dw.db
banco-dw export     # exporta as views vw_* para build/exports/*.csv
banco-dw profile    # perfil das colunas brutas
pytest              # testes
```

Não há dependência em tempo de execução: só a biblioteca padrão (`sqlite3`, `csv`).

## Dados

`data/raw/` traz uma base sintética gerada por `banco-dw gerar` (`src/banco_dw/gerador.py`). São 500 clientes, cerca de 725 contas e 79 mil transações entre jan/2025 e nov/2026. O gerador é determinístico, então a mesma seed produz os mesmos arquivos, e não tem dependências.

- **Comportamento:** salário perto do dia 5 (com 13º em dezembro), compras com sazonalidade (Black Friday e fim de ano), depósitos em poupança, e saldo final de cada conta coerente com o próprio extrato.
- **Sujeira proposital (~0,4% das linhas):** datas `dd/mm/aaaa`, valores `R$ 1.234,56`, tipos `Crédito`/`C`/`DEBITO`, IDs duplicados, conta inexistente, valor zerado e datas impossíveis. Tudo isso exercita a limpeza, a quarentena e o quality gate com volume de verdade.
- **Amostra para os testes:** a amostra original (20 clientes, 100 transações) ficou em `tests/fixtures/amostra/` como fixture estável.

```bash
banco-dw gerar --clientes 2000 --seed 7   # outra base, maior
```

## Dashboard

`dashboard/` é uma aplicação React + TypeScript (Vite) que lê um snapshot JSON gerado pelo próprio pipeline.
Não tem nenhum dado fixo no código, então o que aparece na tela é o que passou pelo quality gate.

```bash
banco-dw export --json dashboard/public/data/dashboard.json   # snapshot do banco publicado
cd dashboard && npm install && npm run dev                      # http://localhost:5173
```

- Filtros na sidebar (ano, período, cidade, tipo de conta e de transação), 4 KPIs, evolução mensal, mix de transações, crédito vs débito e o ranking de clientes.
- Transações em alerta (limites de `cfg_parametros`) e uma seção de qualidade dos dados (linhagem e resultado de cada teste), que só existem porque o pipeline registra esses metadados.
- Os filtros ficam na URL, então um recorte pode ser compartilhado por link. Funciona no celular (a sidebar vira menu).
- Escolhendo um mês, os gráficos passam a mostrar os dias desse mês (evolução acumulada e crédito vs débito por dia).
- O snapshot vem no grão da transação, em formato colunar compacto (centavos inteiros, dia como deslocamento): são 79 mil linhas em ~750 KB com gzip. O teste `test_snapshot_dashboard_reconcilia_com_kpi` garante que a soma bate com `vw_kpi_mensal`.
- Deploy no Netlify via `netlify.toml` (base `dashboard/`).

## Camadas

| Camada | Tabelas | Regra |
|---|---|---|
| **Staging** | `stg_clientes`, `stg_contas`, `stg_transacoes` | Cópia fiel do arquivo, tudo `TEXT`, com `_arquivo` e `_linha` para rastreabilidade. Nenhuma limpeza. |
| **Core** | `dim_clientes`, `dim_contas`, `dim_data`, `fato_transacoes` | Tipado, com `CHECK` e `FOREIGN KEY`. Domínios canônicos (`credito`/`debito`, `corrente`/`poupanca`). |
| **Quarentena** | `rej_registros` | Toda linha que não entrou no core, com arquivo, linha e motivo. |
| **Gold** | `vw_*` | Views de consumo. Os limites de negócio vêm de `cfg_parametros`, não ficam fixos no SQL. |
| **Metadados** | `meta_execucoes`, `meta_qualidade` | Execução, versão do código (git sha), contagens e resultado de cada teste. |

### Views gold
- `vw_transacoes_enriquecidas`: fato + todas as dimensões, com `valor_com_sinal`
- `vw_kpi_mensal`: volume, ticket médio, crédito, débito, fluxo líquido e clientes transacionando
- `vw_alertas_transacao`: `flag_valor_alto` e `flag_valor_maior_que_renda` (parametrizáveis)
- `vw_clientes_ativos`: recência e atividade em 30/60/90 dias, **incluindo quem nunca transacionou**
- `vw_ranking_clientes`: `RANK()` por volume e por frequência
- `vw_top_contas_saldo`: carteira com `rank_saldo`
- `vw_primeira_transacao_cliente`: cohort por mês da primeira transação

## Qualidade de dados

Os testes ficam em [`src/banco_dw/sql/tests/`](src/banco_dw/sql/tests/), um arquivo `.sql` por regra.
Cada query devolve as linhas que **violam** a regra. Se algum teste `error` falhar, o build
termina com código 2, o banco publicado continua intacto e o banco candidato fica em
`build/banco_dw.failed.db` para investigação.

| Teste | Severidade | O que garante |
|---|---|---|
| `reconciliacao_contagens` | error | staging = core + quarentena (nenhuma linha some) |
| `taxa_rejeicao` | error | rejeição por entidade ≤ `taxa_max_rejeicao` (5%) |
| `staging_nao_vazio` | error | nenhum arquivo chegou vazio |
| `kpi_credito_mais_debito` | error | total = crédito + débito em todo mês |
| `kpi_bate_com_fato` | error | a gold não perde nem duplica linhas em relação ao fato |
| `dominio_tipo_transacao` | error | crédito e débito existem no fato |
| `dim_data_continua` | error | calendário sem buracos, com anos completos |
| `clientes_sem_conta` | warn | cliente cadastrado sem conta |
| `contas_sem_transacao` | warn | conta sem movimento no período |

## Decisões técnicas

- **ELT com staging em `TEXT`**: o bruto é preservado exatamente como chegou. Toda regra de limpeza
  fica em [`10_transform.sql`](src/banco_dw/sql/10_transform.sql), versionada e auditável, e não espalhada em scripts.
- **Quarentena em vez de `dropna`**: linha inválida não some em silêncio. Ela vai para `rej_registros`
  com o motivo, e a taxa de rejeição é monitorada pelo gate.
- **Publicação atômica**: o build é feito num arquivo temporário e o `os.replace` troca o arquivo só no fim.
  Quem consome (dashboard ou Power BI) nunca lê um banco pela metade nem um banco que reprovou na qualidade.
- **Normalização sem acento**: `norm()` (UDF Python) aplica `casefold` e remove acentos.
  O `lower()` do SQLite só trata ASCII, e por isso o `LIKE '%deb%'` não casava com `débito`.
- **Duplicidade**: vale a primeira ocorrência no arquivo; as seguintes vão para a quarentena.
- **Atividade relativa à última data do dataset**, não a hoje: o resultado é reprodutível.

## Changelog

**v0.2.0**
- Corrigido: `total_debito` era sempre 0 (o `LIKE '%deb%'` não casava com `débito`). Há teste de regressão.
- Corrigido: `vw_clientes_ativos` não mostrava clientes sem transação.
- Pipeline com um comando só (`banco-dw build`), quality gate bloqueante, quarentena e metadados de execução.
- `dim_data` virou um calendário contínuo; as views não usam mais `ORDER BY`; os parâmetros foram para `cfg_parametros`.
- `vw_mix_mensal` foi incorporada à `vw_kpi_mensal`, e `vw_alertas_por_renda` à `vw_alertas_transacao`.
- Sem pandas; 47 testes (pytest); CI no GitHub Actions.
- Gerador de dados sintéticos realistas (`banco-dw gerar`), com 79 mil transações em `data/raw/`.
- Alertas de risco valem só para saídas (crédito de salário acima da renda é o esperado); limite padrão de R$ 10.000.
- Dashboard novo em `dashboard/` alimentado por `banco-dw export --json`, no lugar do protótipo antigo com dados fixos no código.

## Roadmap
- [ ] Carga incremental com watermark e upsert
- [ ] Valores monetários em centavos (`INTEGER`) e reconciliação de saldo
- [ ] SCD tipo 2 em clientes e contas
- [ ] Detecção de anomalia por comportamento do próprio cliente
- [ ] ADRs das decisões de modelagem
