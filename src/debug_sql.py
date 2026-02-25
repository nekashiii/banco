import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "data" / "banco_portfolio.db"

conn = sqlite3.connect(DB)
cur = conn.cursor()

query = """
SELECT tipo_transacao, COUNT(*) 
FROM fato_transacoes
GROUP BY tipo_transacao;
"""

rows = cur.execute(query).fetchall()

print(rows)

conn.close()
