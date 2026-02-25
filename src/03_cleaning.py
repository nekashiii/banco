import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
OUT  = DATA / "clean"
OUT.mkdir(parents=True, exist_ok=True)

def main():
    clientes = pd.read_csv(DATA / "clientes.csv")
    contas   = pd.read_csv(DATA / "contas.csv")
    trans    = pd.read_csv(DATA / "transacoes.csv")

    clientes["cidade"] = clientes["cidade"].astype(str).str.strip()
    clientes["nome"]   = clientes["nome"].astype(str).str.strip()
    clientes["renda"]  = pd.to_numeric(clientes["renda"], errors="coerce")

    contas["tipo"]  = contas["tipo"].astype(str).str.strip().str.lower()
    contas["saldo"] = pd.to_numeric(contas["saldo"], errors="coerce")

    trans["tipo"]  = trans["tipo"].astype(str).str.strip().str.lower()
    trans["data"]  = pd.to_datetime(trans["data"], errors="coerce").dt.strftime("%Y-%m-%d")
    trans["valor"] = pd.to_numeric(trans["valor"], errors="coerce")

    trans = trans.dropna(subset=["data", "valor"])
    trans = trans[trans["valor"] > 0]

    clientes.to_csv(OUT / "clientes_clean.csv", index=False)
    contas.to_csv(OUT / "contas_clean.csv", index=False)
    trans.to_csv(OUT / "transacoes_clean.csv", index=False)

    print("OK ->", OUT)

if __name__ == "__main__":
    main()
