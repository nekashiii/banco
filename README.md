# Projeto Portfólio — Data Warehouse Bancário (SQLite + SQL + Power BI)

## O que esse projeto simula
Um fluxo **realista** de dados para analytics bancário:

1. **Staging (raw)**: ingestão de CSVs (`stg_*`)
2. **Core (modelado)**: **Star Schema** (dimensões + fato)
3. **Gold (marts)**: *views SQL* prontas para consumo no Power BI

## Modelo (Star Schema)
- `dim_clientes` (perfil do cliente)
- `dim_contas` (contas vinculadas ao cliente)
- `dim_data` (calendário)
- `fato_transacoes` (eventos transacionais)

Views:
- `vw_transacoes_enriquecidas`: join completo (fato + dims)
- `vw_kpi_mensal`: KPIs por mês
- `vw_alertas_transacao`: flags simples de risco

## Como rodar
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
python src/build_db.py
```

## Power BI
Opção A (mais "banco"): conectar no arquivo `data/banco_portfolio.db` (SQLite) e importar as views `vw_*`.

Opção B: importar as tabelas `dim_*` e `fato_*` e criar medidas DAX.

Recomendação: usar as views `vw_*` como camada Gold para facilitar.
