"""O banco é construído em um arquivo temporário e só substitui o publicado
(os.replace, atômico) se nenhum teste de severidade error falhar. Caso contrário
o publicado fica intacto e o candidato vai para build/banco_dw.failed.db."""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import subprocess
import time
import uuid
from contextlib import closing
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from banco_dw import udf
from banco_dw.config import CONTRATOS, SQL_DIR, Settings
from banco_dw.quality import QualityGateError, Resultado, carregar_testes, executar
from banco_dw.staging import carregar_staging

log = logging.getLogger(__name__)

TABELAS_CORE = ("dim_clientes", "dim_contas", "dim_data", "fato_transacoes", "rej_registros")


@dataclass
class RunReport:
    run_id: str
    iniciado_em: str
    status: str = "RUNNING"
    finalizado_em: str | None = None
    duracao_s: float | None = None
    versao_codigo: str | None = None
    db_path: str | None = None
    staging: dict[str, int] = field(default_factory=dict)
    core: dict[str, int] = field(default_factory=dict)
    rejeicoes_por_motivo: dict[str, int] = field(default_factory=dict)
    qualidade: list[dict] = field(default_factory=list)


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _versao_codigo() -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, check=True, timeout=5,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _exec_sql(conn: sqlite3.Connection, nome: str) -> None:
    t0 = time.perf_counter()
    conn.executescript((SQL_DIR / nome).read_text(encoding="utf-8"))
    log.info("sql %-18s %.3fs", nome, time.perf_counter() - t0)


def _contar(conn: sqlite3.Connection, tabela: str) -> int:
    return conn.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]


def _gravar_metadados(conn: sqlite3.Connection, report: RunReport, resultados: list[Resultado]) -> None:
    conn.execute(
        "INSERT INTO meta_execucoes VALUES (?, ?, ?, ?, ?, ?)",
        (report.run_id, report.iniciado_em, report.finalizado_em, report.status,
         report.versao_codigo, json.dumps({"staging": report.staging, "core": report.core})),
    )
    conn.executemany(
        "INSERT INTO meta_qualidade VALUES (?, ?, ?, ?, ?, ?)",
        [(report.run_id, r.teste.nome, r.teste.severidade, r.violacoes, r.status, r.teste.descricao)
         for r in resultados],
    )
    conn.commit()


def _salvar_report(settings: Settings, report: RunReport) -> Path:
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    path = settings.runs_dir / f"{report.run_id}.json"
    path.write_text(json.dumps(asdict(report), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def build(settings: Settings) -> RunReport:
    t0 = time.perf_counter()
    report = RunReport(
        run_id=datetime.now().strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:6],
        iniciado_em=_agora(),
        versao_codigo=_versao_codigo(),
    )
    log.info("build %s iniciado (código %s)", report.run_id, report.versao_codigo or "?")

    settings.build_dir.mkdir(parents=True, exist_ok=True)
    candidato = settings.build_dir / "banco_dw.tmp.db"
    falhou = settings.build_dir / "banco_dw.failed.db"
    candidato.unlink(missing_ok=True)

    with closing(sqlite3.connect(candidato)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        udf.registrar(conn)

        _exec_sql(conn, "00_schema.sql")
        conn.executemany("INSERT INTO cfg_parametros VALUES (?, ?, ?)", settings.parametros.como_linhas())

        report.staging = carregar_staging(conn, settings.raw_dir, CONTRATOS)
        conn.commit()

        _exec_sql(conn, "10_transform.sql")
        _exec_sql(conn, "20_marts.sql")

        report.core = {t: _contar(conn, t) for t in TABELAS_CORE}
        report.rejeicoes_por_motivo = {
            f"{ent}: {motivo}": n
            for ent, motivo, n in conn.execute(
                "SELECT entidade, motivo, COUNT(*) FROM rej_registros GROUP BY 1, 2 ORDER BY 1, 3 DESC"
            )
        }
        for t, n in report.core.items():
            log.info("core %-16s %6d linhas", t, n)
        for motivo, n in report.rejeicoes_por_motivo.items():
            log.warning("rejeitado %-45s %d", motivo, n)

        resultados = executar(conn, carregar_testes(SQL_DIR / "tests"))
        falhas = [r for r in resultados if r.status == "FAIL"]

        report.qualidade = [
            {"teste": r.teste.nome, "severidade": r.teste.severidade,
             "status": r.status, "violacoes": r.violacoes}
            for r in resultados
        ]
        report.status = "FAILED" if falhas else "SUCCESS"
        report.finalizado_em = _agora()
        report.duracao_s = round(time.perf_counter() - t0, 3)
        _gravar_metadados(conn, report, resultados)

    if falhas:
        os.replace(candidato, falhou)
        report.db_path = str(falhou)
        _salvar_report(settings, report)
        log.error("quality gate bloqueou a publicação; banco candidato em %s", falhou)
        raise QualityGateError(falhas)

    try:
        os.replace(candidato, settings.db_path)
    except PermissionError as e:
        raise PermissionError(
            f"Não foi possível substituir {settings.db_path}: o arquivo está aberto em outro programa "
            "(Power BI, DB Browser...). Feche-o e rode de novo."
        ) from e
    falhou.unlink(missing_ok=True)
    report.db_path = str(settings.db_path)
    path = _salvar_report(settings, report)
    log.info("publicado %s em %.2fs (relatório: %s)", settings.db_path, report.duracao_s, path)
    return report
