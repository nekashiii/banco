import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"


def assert_rule(name, condition):
    if condition:
        return {"rule": name, "status": "PASS"}
    return {"rule": name, "status": "FAIL"}

def main():
    clientes = pd.read_csv(DATA / "clientes.csv")
    contas = pd.read_csv(DATA / "contas.csv")
    trans = pd.read_csv(DATA / "transacoes.csv")

    report = []

    # clientes
    report.append(assert_rule("clientes.id_cliente unico", clientes["id_cliente"].is_unique))
    report.append(assert_rule("clientes.id_cliente sem nulo", clientes["id_cliente"].notna().all()))
    report.append(assert_rule("clientes.idade entre 0 e 100", clientes["idade"].between(0, 100).all()))
    report.append(assert_rule("clientes.renda >= 0", (clientes["renda"] >= 0).all()))
    report.append(assert_rule("clientes.cidade não vazia", clientes["cidade"].astype(str).str.strip().ne("").all()))

    # contas
    report.append(assert_rule("contas.id_conta unico", contas["id_conta"].is_unique))
    report.append(assert_rule("contas.id_cliente existe em clientes",
                             contas["id_cliente"].isin(clientes["id_cliente"]).all()))

    # transacoes
    report.append(assert_rule("transacoes.id_transacao unico", trans["id_transacao"].is_unique))
    report.append(assert_rule("transacoes.id_conta existe em contas",
                             trans["id_conta"].isin(contas["id_conta"]).all()))
    report.append(assert_rule("transacoes.valor > 0", (trans["valor"] > 0).all()))

    # data parse
    parsed = pd.to_datetime(trans["data"], errors="coerce")
    report.append(assert_rule("transacoes.data válida", parsed.notna().all()))

    # tipo
    tipos_validos = {"crédito", "débito"}
    norm_tipo = trans["tipo"].astype(str).str.lower().str.strip()
    report.append(assert_rule("transacoes.tipo apenas crédito/débito",
                             norm_tipo.isin(tipos_validos).all()))

    df_report = pd.DataFrame(report)
    print(df_report)

    # falhas
    fails = df_report[df_report["status"] == "FAIL"]
    if len(fails):
        print("\nREGRAS QUE FALHARAM:")
        print(fails)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
