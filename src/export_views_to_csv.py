import sqlite3
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "data" / "banco_portfolio.db"
OUT = BASE / "data" / "gold_exports"

OUT.mkdir(exist_ok=True)

views = [
    "vw_kpi_mensal",
    "vw_mix_mensal",
    "vw_ranking_clientes",
    "vw_clientes_ativos",
    "vw_alertas_transacao",
    "vw_alertas_por_renda",
    "vw_top_contas_saldo",
    "vw_primeira_transacao_cliente"
]

conn = sqlite3.connect(DB)

for v in views:
    df = pd.read_sql_query(f"SELECT * FROM {v}", conn)
    path = OUT / f"{v}.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    print(f"Exportado: {path}")

conn.close()
print("Exportação concluída ✅")
