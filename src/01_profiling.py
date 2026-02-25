import pandas as pd
from pathlib import Path

# raiz do projeto
BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"


def profile(df, name, pk=None):
    print(f"\n==== {name} ====")
    print("Linhas:", len(df))
    print("Colunas:", list(df.columns))
    print("\nTipos:\n", df.dtypes)

    nulls = df.isna().mean().sort_values(ascending=False)
    print("\n% nulos:\n", (nulls * 100).round(2))

    if pk and pk in df.columns:
        dup = df[pk].duplicated().sum()
        print(f"\nDuplicados em {pk}: {dup}")

    print("\nAmostra:\n", df.head(3))

def main():
    clientes = pd.read_csv(DATA / "clientes.csv")
    contas = pd.read_csv(DATA / "contas.csv")
    trans = pd.read_csv(DATA / "transacoes.csv")

    profile(clientes, "clientes", pk="id_cliente")
    profile(contas, "contas", pk="id_conta")
    profile(trans, "transacoes", pk="id_transacao")

if __name__ == "__main__":
    main()
