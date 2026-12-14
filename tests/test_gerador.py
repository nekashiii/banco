from __future__ import annotations

from banco_dw.config import Settings
from banco_dw.gerador import gerar
from banco_dw.pipeline import build
from conftest import query


def test_gerador_e_deterministico(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    gerar(a, clientes=40, seed=7)
    gerar(b, clientes=40, seed=7)
    for nome in ("clientes.csv", "contas.csv", "transacoes.csv"):
        assert (a / nome).read_bytes() == (b / nome).read_bytes()


def test_seed_diferente_gera_dados_diferentes(tmp_path):
    gerar(tmp_path / "a", clientes=40, seed=1)
    gerar(tmp_path / "b", clientes=40, seed=2)
    assert (tmp_path / "a" / "transacoes.csv").read_bytes() != (tmp_path / "b" / "transacoes.csv").read_bytes()


def test_dados_gerados_passam_no_gate_e_exercitam_a_quarentena(tmp_path):
    gerar(tmp_path / "raw", clientes=60, seed=3)
    s = Settings(raw_dir=tmp_path / "raw", build_dir=tmp_path / "build")
    report = build(s)

    assert report.status == "SUCCESS"
    motivos = {m.split(": ", 1)[1] for m in report.rejeicoes_por_motivo}
    assert {"id_cliente duplicado", "id_transacao duplicado", "data ausente ou inválida"} <= motivos
    assert query(s.db_path, "SELECT COUNT(DISTINCT tipo_transacao) FROM fato_transacoes") == [(2,)]


def test_saldo_das_contas_nunca_negativo(tmp_path):
    gerar(tmp_path / "raw", clientes=60, seed=5)
    s = Settings(raw_dir=tmp_path / "raw", build_dir=tmp_path / "build")
    build(s)
    assert query(s.db_path, "SELECT COUNT(*) FROM dim_contas WHERE saldo < 0") == [(0,)]
