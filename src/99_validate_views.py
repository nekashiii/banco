from pathlib import Path
import sqlite3

BASE = Path(__file__).resolve().parents[1]
DB = BASE / "data" / "banco_portfolio.db"

queries = {
    "vw_clientes_ativos (10)": "SELECT * FROM vw_clientes_ativos LIMIT 10;",
    "vw_ranking_clientes (5)": "SELECT * FROM vw_ranking_clientes ORDER BY total_transacionado DESC LIMIT 5;",
    "vw_mix_mensal": "SELECT * FROM vw_mix_mensal ORDER BY ano_mes;",
    "vw_alertas_por_renda (10)": "SELECT id_transacao, id_cliente, valor, renda_mensal, flag_valor_maior_que_renda FROM vw_alertas_por_renda WHERE flag_valor_maior_que_renda=1 LIMIT 10;",
    "vw_top_contas_saldo (5)": "SELECT * FROM vw_top_contas_saldo LIMIT 5;",
    "vw_primeira_transacao_cliente (10)": "SELECT * FROM vw_primeira_transacao_cliente LIMIT 10;",
}

def main():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    for name, q in queries.items():
        print("\n===", name, "===")
        rows = cur.execute(q).fetchall()
        print("rows:", len(rows))
        for r in rows[:5]:
            print(r)

    conn.close()

if __name__ == "__main__":
    main()
