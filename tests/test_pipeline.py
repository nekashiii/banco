from __future__ import annotations

import dataclasses
import json

import pytest
from conftest import escrever_raw, query

from banco_dw.cli import main
from banco_dw.config import Parametros, Settings
from banco_dw.pipeline import build
from banco_dw.quality import QualityGateError
from banco_dw.staging import ContratoError


def test_build_amostra_publica_e_passa_gate(settings_amostra):
    report = build(settings_amostra)
    assert report.status == "SUCCESS"
    assert settings_amostra.db_path.is_file()
    assert report.staging == {"clientes": 20, "contas": 30, "transacoes": 100}
    assert all(q["status"] != "FAIL" for q in report.qualidade)


def test_regressao_total_debito_nao_e_zero(settings_amostra):
    build(settings_amostra)
    (debito,) = query(settings_amostra.db_path, "SELECT SUM(total_debito) FROM vw_kpi_mensal")[0]
    (esperado,) = query(settings_amostra.db_path,
                        "SELECT SUM(valor) FROM fato_transacoes WHERE tipo_transacao = 'debito'")[0]
    assert debito > 0
    assert debito == pytest.approx(esperado, abs=0.1)


def test_relatorio_json_e_metadados(settings_amostra):
    report = build(settings_amostra)
    salvo = json.loads((settings_amostra.runs_dir / f"{report.run_id}.json").read_text(encoding="utf-8"))
    assert salvo["status"] == "SUCCESS"
    assert query(settings_amostra.db_path, "SELECT status FROM meta_execucoes") == [("SUCCESS",)]
    assert len(query(settings_amostra.db_path, "SELECT * FROM meta_qualidade")) == len(report.qualidade)


def test_normalizacao_e_quarentena(settings_sujo):
    build(settings_sujo)
    db = settings_sujo.db_path

    assert query(db, "SELECT id_cliente, nome, renda_mensal FROM dim_clientes ORDER BY 1") == [
        (1, "Ana Souza", 5000.0),
        (2, "Bruno Lima", 8500.5),
    ]
    assert query(db, "SELECT id_conta, tipo_conta, saldo FROM dim_contas ORDER BY 1") == [
        (10, "corrente", 1500.0),
        (11, "poupanca", 2000.0),
    ]
    assert query(db, "SELECT id_transacao, data, tipo_transacao, valor FROM fato_transacoes ORDER BY 1") == [
        (100, "2025-01-10", "credito", 100.0),
        (101, "2025-01-15", "debito", 40.0),
        (102, "2025-02-15", "debito", 1250.75),
    ]

    rejeicoes = dict(query(db, "SELECT entidade || ':' || id_origem, motivo FROM rej_registros"))
    assert rejeicoes == {
        "clientes:2": "id_cliente duplicado",
        "clientes:3": "idade ausente ou fora de 0-120",
        "clientes:4": "cidade vazia",
        "contas:12": "cliente inexistente ou rejeitado",
        "contas:13": "tipo_conta desconhecido",
        "transacoes:103": "data ausente ou inválida",
        "transacoes:104": "conta inexistente ou rejeitada",
        "transacoes:105": "valor ausente, inválido ou <= 0",
        "transacoes:106": "tipo_transacao desconhecido",
        "transacoes:100": "id_transacao duplicado",
    }


def test_quarentena_guarda_linha_do_arquivo(settings_sujo):
    build(settings_sujo)
    linhas = query(settings_sujo.db_path,
                   "SELECT arquivo, linha_arquivo FROM rej_registros WHERE id_origem = '106'")
    assert linhas == [("transacoes.csv", 8)]


def test_dim_data_cobre_ano_inteiro(settings_sujo):
    build(settings_sujo)
    assert query(settings_sujo.db_path, "SELECT MIN(data), MAX(data), COUNT(*) FROM dim_data") == [
        ("2025-01-01", "2025-12-31", 365)
    ]


def test_parametros_controlam_alertas(settings_sujo):
    s = dataclasses.replace(
        settings_sujo, parametros=Parametros(limite_valor_alto=1000, taxa_max_rejeicao=1.0))
    build(s)
    flagged = query(s.db_path, "SELECT id_transacao FROM vw_alertas_transacao WHERE flag_valor_alto = 1")
    assert flagged == [(102,)]


def test_clientes_sem_transacao_aparecem_em_ativos(settings_amostra):
    build(settings_amostra)
    db = settings_amostra.db_path
    assert query(db, "SELECT COUNT(*) FROM vw_clientes_ativos") == query(db, "SELECT COUNT(*) FROM dim_clientes")
    assert query(db, "SELECT ultima_data, ativo_90d FROM vw_clientes_ativos WHERE id_cliente = 19") == [(None, 0)]


def test_gate_bloqueia_e_preserva_banco_publicado(settings_sujo):
    build(settings_sujo)
    antes = settings_sujo.db_path.read_bytes()

    rigido = dataclasses.replace(settings_sujo, parametros=Parametros(taxa_max_rejeicao=0.05))
    with pytest.raises(QualityGateError) as exc:
        build(rigido)

    assert "taxa_rejeicao" in {f.teste.nome for f in exc.value.falhas}
    assert settings_sujo.db_path.read_bytes() == antes, "banco publicado não pode mudar"
    assert (settings_sujo.build_dir / "banco_dw.failed.db").is_file()


def test_gate_pega_tipo_de_transacao_sumindo(tmp_path):
    so_credito = "id_transacao,id_conta,data,valor,tipo\n1,10,2025-01-10,100,crédito\n"
    s = Settings(
        raw_dir=escrever_raw(tmp_path / "raw", transacoes=so_credito),
        build_dir=tmp_path / "build",
        parametros=Parametros(taxa_max_rejeicao=1.0),
    )
    with pytest.raises(QualityGateError) as exc:
        build(s)
    assert "dominio_tipo_transacao" in {f.teste.nome for f in exc.value.falhas}


def test_contrato_coluna_faltando(settings_sujo):
    (settings_sujo.raw_dir / "contas.csv").write_text("id_conta,id_cliente,saldo\n1,1,10\n", encoding="utf-8")
    with pytest.raises(ContratoError, match="tipo"):
        build(settings_sujo)


def test_contrato_arquivo_ausente(settings_sujo):
    (settings_sujo.raw_dir / "clientes.csv").unlink()
    with pytest.raises(ContratoError, match="não encontrado"):
        build(settings_sujo)


def test_cli_build_e_export(settings_amostra):
    args = ["--raw-dir", str(settings_amostra.raw_dir), "--build-dir", str(settings_amostra.build_dir)]
    assert main([*args, "build"]) == 0
    assert main([*args, "export"]) == 0
    assert (settings_amostra.export_dir / "vw_kpi_mensal.csv").is_file()


def test_cli_exit_code_do_gate(settings_sujo):
    args = ["--raw-dir", str(settings_sujo.raw_dir), "--build-dir", str(settings_sujo.build_dir)]
    assert main([*args, "build"]) == 2


def test_snapshot_dashboard_reconcilia_com_kpi(settings_amostra, tmp_path):
    assert main(["--raw-dir", str(settings_amostra.raw_dir), "--build-dir", str(settings_amostra.build_dir), "build"]) == 0
    destino = tmp_path / "dash.json"
    assert main(["--raw-dir", str(settings_amostra.raw_dir), "--build-dir", str(settings_amostra.build_dir),
                 "export", "--json", str(destino)]) == 0
    snap = json.loads(destino.read_text(encoding="utf-8"))

    tx = snap["transacoes"]
    i = {c: n for n, c in enumerate(tx["colunas"])}
    total_kpi = query(settings_amostra.db_path, "SELECT ROUND(SUM(total_transacionado), 2) FROM vw_kpi_mensal")[0][0]
    assert sum(r[i["centavos"]] for r in tx["linhas"]) == round(total_kpi * 100)
    assert {r[i["debito"]] for r in tx["linhas"]} == {0, 1}
    assert len(snap["clientes"]) == 20
    assert all(q["status"] != "FAIL" for q in snap["qualidade"])
