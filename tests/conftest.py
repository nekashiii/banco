from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from banco_dw.config import Parametros, Settings

ROOT = Path(__file__).resolve().parents[1]

CLIENTES = """\
id_cliente,nome,idade,cidade,renda
1,  Ana   Souza ,30,São Paulo,5000.00
2,Bruno Lima,45,Recife,"8.500,50"
2,Bruno Duplicado,45,Recife,1000
3,Carla Dias,150,Natal,3000
4,Davi Reis,28,,2000
"""

CONTAS = """\
id_conta,id_cliente,tipo,saldo
10,1,Corrente,1500.00
11,2,POUPANÇA,"R$ 2.000,00"
12,99,corrente,10
13,1,investimento,10
"""

TRANSACOES = """\
id_transacao,id_conta,data,valor,tipo
100,10,2025-01-10,100.00,crédito
101,10,2025-01-15,40.00,DÉBITO
102,11,15/02/2025,"1.250,75", Debito
103,11,2025-02-30,10,crédito
104,12,2025-03-01,10,crédito
105,10,2025-03-01,-5,débito
106,10,2025-03-02,10,pix
100,10,2025-03-03,999,crédito
"""


def escrever_raw(pasta: Path, clientes=CLIENTES, contas=CONTAS, transacoes=TRANSACOES) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "clientes.csv").write_text(clientes, encoding="utf-8")
    (pasta / "contas.csv").write_text(contas, encoding="utf-8")
    (pasta / "transacoes.csv").write_text(transacoes, encoding="utf-8")
    return pasta


@pytest.fixture
def settings_sujo(tmp_path: Path) -> Settings:
    return Settings(
        raw_dir=escrever_raw(tmp_path / "raw"),
        build_dir=tmp_path / "build",
        parametros=Parametros(taxa_max_rejeicao=1.0),
    )


@pytest.fixture
def settings_amostra(tmp_path: Path) -> Settings:
    return Settings(raw_dir=ROOT / "tests" / "fixtures" / "amostra", build_dir=tmp_path / "build")


def query(db: Path, sql: str, params=()) -> list[tuple]:
    with sqlite3.connect(db) as conn:
        return conn.execute(sql, params).fetchall()
