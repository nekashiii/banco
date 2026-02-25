"""
Build do DW bancário (SQLite):
- Lê arquivos CLEAN (data/clean/*.csv)
- Cria DB do zero (data/banco_portfolio.db)
- Cria schema (staging + core)
- Carrega staging
- Popula core (dim/fato)
- Cria camada Gold (views)

Rodar na raiz do projeto:
  python .\src\03_cleaning.py
  python .\src\build_db.py
"""

from pathlib import Path
import sqlite3
import pandas as pd
import time

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
CLEAN = DATA / "clean"
SQL_DIR = BASE / "sql"
DB_PATH = DATA / "banco_portfolio.db"


def log(msg: str) -> None:
    print(f"[build_db] {msg}")


def exec_sql_file(cur: sqlite3.Cursor, path: Path) -> None:
    log(f"Executando SQL: {path.name}")
    cur.executescript(path.read_text(encoding="utf-8"))


def count(cur: sqlite3.Cursor, table: str) -> int:
    return cur.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def assert_files_exist(paths: list[Path], hint: str) -> None:
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        raise FileNotFoundError(hint + "\n" + "\n".join(missing))


def main() -> None:
    t0 = time.time()

    # 0) Pré-checagens
    assert_files_exist(
        [
            CLEAN / "clientes_clean.csv",
            CLEAN / "contas_clean.csv",
            CLEAN / "transacoes_clean.csv",
        ],
        "Arquivos clean não encontrados. Rode primeiro o 03_cleaning.py:",
    )
    assert_files_exist(
        [
            SQL_DIR / "01_schema.sql",
            SQL_DIR / "02_views_marts.sql",
        ],
        "Arquivos SQL não encontrados. Verifique a pasta sql/:",
    )

    # 1) Extrair (read)
    log("Lendo arquivos clean...")
    clientes = pd.read_csv(CLEAN / "clientes_clean.csv").rename(
        columns={"renda": "renda_mensal"}
    )
    contas = pd.read_csv(CLEAN / "contas_clean.csv").rename(
        columns={"tipo": "tipo_conta"}
    )
    trans = pd.read_csv(CLEAN / "transacoes_clean.csv").rename(
        columns={"tipo": "tipo_transacao"}
    )

    # garantir data ISO
    trans["data"] = pd.to_datetime(trans["data"], errors="coerce").dt.strftime("%Y-%m-%d")

    # 2) Recriar DB (idempotente)
    if DB_PATH.exists():
        log("Removendo banco antigo...")
        DB_PATH.unlink()

    log(f"Criando banco: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # (boa prática) integridade referencial
    cur.execute("PRAGMA foreign_keys = ON;")

    try:
        # 3) Criar schema
        exec_sql_file(cur, SQL_DIR / "01_schema.sql")

        # 4) Load staging
        log("Carregando staging...")
        clientes.to_sql("stg_clientes", conn, if_exists="append", index=False)
        contas.to_sql("stg_contas", conn, if_exists="append", index=False)
        trans.to_sql("stg_transacoes", conn, if_exists="append", index=False)

        # 5) Transformar para core (dim/fato)
        log("Populando Core (dim/fato)...")
        cur.executescript(
            """
            INSERT INTO dim_clientes (id_cliente, nome, idade, cidade, renda_mensal)
            SELECT id_cliente, nome, idade, cidade, renda_mensal
            FROM stg_clientes;

            INSERT INTO dim_contas (id_conta, id_cliente, tipo_conta, saldo)
            SELECT id_conta, id_cliente, tipo_conta, saldo
            FROM stg_contas;

            INSERT OR IGNORE INTO dim_data (
              data, ano, mes, dia, trimestre, nome_mes, dia_semana, nome_dia_semana, is_fim_de_semana
            )
            SELECT
              t.data,
              CAST(strftime('%Y', t.data) AS INTEGER),
              CAST(strftime('%m', t.data) AS INTEGER),
              CAST(strftime('%d', t.data) AS INTEGER),
              ((CAST(strftime('%m', t.data) AS INTEGER)-1)/3)+1,
              CASE strftime('%m', t.data)
                WHEN '01' THEN 'Jan' WHEN '02' THEN 'Fev' WHEN '03' THEN 'Mar'
                WHEN '04' THEN 'Abr' WHEN '05' THEN 'Mai' WHEN '06' THEN 'Jun'
                WHEN '07' THEN 'Jul' WHEN '08' THEN 'Ago' WHEN '09' THEN 'Set'
                WHEN '10' THEN 'Out' WHEN '11' THEN 'Nov' WHEN '12' THEN 'Dez'
              END,
              CAST(strftime('%w', t.data) AS INTEGER),
              CASE strftime('%w', t.data)
                WHEN '0' THEN 'Dom' WHEN '1' THEN 'Seg' WHEN '2' THEN 'Ter'
                WHEN '3' THEN 'Qua' WHEN '4' THEN 'Qui' WHEN '5' THEN 'Sex'
                WHEN '6' THEN 'Sáb'
              END,
              CASE WHEN strftime('%w', t.data) IN ('0','6') THEN 1 ELSE 0 END
            FROM stg_transacoes t
            WHERE t.data IS NOT NULL;

            INSERT INTO fato_transacoes (id_transacao, id_conta, data, tipo_transacao, valor)
            SELECT id_transacao, id_conta, data, tipo_transacao, valor
            FROM stg_transacoes;
            """
        )

        # 6) Gold (views)
        exec_sql_file(cur, SQL_DIR / "02_views_marts.sql")

        conn.commit()

        # 7) Observabilidade (logs finais)
        log("Contagens:")
        for t in [
            "stg_clientes",
            "stg_contas",
            "stg_transacoes",
            "dim_clientes",
            "dim_contas",
            "dim_data",
            "fato_transacoes",
        ]:
            log(f" - {t}: {count(cur, t)}")

        log(f"Concluído em {time.time()-t0:.2f}s ✅")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
