from __future__ import annotations

import argparse
import csv
import logging
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from banco_dw.config import Settings
from banco_dw.quality import QualityGateError
from banco_dw.staging import ContratoError

log = logging.getLogger("banco_dw")


def _abrir_publicado(settings: Settings) -> sqlite3.Connection:
    if not settings.db_path.is_file():
        raise FileNotFoundError(f"{settings.db_path} não existe. Rode `banco-dw build` primeiro.")
    return sqlite3.connect(f"file:{settings.db_path.as_posix()}?mode=ro", uri=True)


def cmd_build(settings: Settings, _args: argparse.Namespace) -> int:
    from banco_dw.pipeline import build

    build(settings)
    return 0


def cmd_export(settings: Settings, args: argparse.Namespace) -> int:
    if args.json:
        from banco_dw import dashboard

        with closing(_abrir_publicado(settings)) as conn:
            path = dashboard.exportar(conn, args.json)
        log.info("snapshot do dashboard em %s", path)
        return 0

    settings.export_dir.mkdir(parents=True, exist_ok=True)
    with closing(_abrir_publicado(settings)) as conn:
        views = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'view' AND name LIKE 'vw\\_%' ESCAPE '\\' ORDER BY name"
        )]
        for v in views:
            cur = conn.execute(f'SELECT * FROM "{v}"')
            path = settings.export_dir / f"{v}.csv"
            with path.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow([d[0] for d in cur.description])
                n = 0
                for row in cur:
                    w.writerow(row)
                    n += 1
            log.info("exportado %-32s %6d linhas", path.name, n)
    return 0


def cmd_gerar(settings: Settings, args: argparse.Namespace) -> int:
    from banco_dw.gerador import gerar

    contagens = gerar(settings.raw_dir, clientes=args.clientes, seed=args.seed)
    log.info("dados brutos gerados em %s: %s", settings.raw_dir, contagens)
    return 0


def cmd_profile(settings: Settings, _args: argparse.Namespace) -> int:
    with closing(_abrir_publicado(settings)) as conn:
        for (tabela,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name LIKE 'stg\\_%' ESCAPE '\\' ORDER BY name"
        ).fetchall():
            total = conn.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0]
            print(f"\n== {tabela} ({total} linhas)")
            print(f"  {'coluna':<14}{'vazios':>8}{'%':>7}{'distintos':>11}  exemplos")
            for col in [r[1] for r in conn.execute(f"PRAGMA table_info({tabela})") if not r[1].startswith("_")]:
                vazios, distintos = conn.execute(
                    f"SELECT SUM(COALESCE(TRIM({col}), '') = ''), COUNT(DISTINCT {col}) FROM {tabela}"
                ).fetchone()
                exemplos = [r[0] for r in conn.execute(
                    f"SELECT {col} FROM {tabela} GROUP BY {col} ORDER BY COUNT(*) DESC LIMIT 3")]
                pct = 100 * (vazios or 0) / total if total else 0
                print(f"  {col:<14}{vazios or 0:>8}{pct:>6.1f}%{distintos:>11}  {exemplos}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="banco-dw", description="Data warehouse bancário")
    p.add_argument("--raw-dir", type=Path, help="pasta dos CSVs brutos (padrão: ./data/raw)")
    p.add_argument("--build-dir", type=Path, help="pasta de saída (padrão: ./build)")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build", help="constrói e valida o DW; publica só se o quality gate passar")
    exp = sub.add_parser("export", help="exporta as views vw_* para CSV")
    exp.add_argument("--json", type=Path, metavar="ARQUIVO",
                     help="em vez de CSV, grava o snapshot do dashboard neste arquivo")
    sub.add_parser("profile", help="perfil das colunas brutas (staging)")
    ger = sub.add_parser("gerar", help="gera CSVs brutos sintéticos (determinísticos) em --raw-dir")
    ger.add_argument("--clientes", type=int, default=500)
    ger.add_argument("--seed", type=int, default=42)
    args = p.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )

    overrides = {k: v for k, v in {"raw_dir": args.raw_dir, "build_dir": args.build_dir}.items() if v}
    settings = Settings(**overrides)
    comandos = {"build": cmd_build, "export": cmd_export, "profile": cmd_profile, "gerar": cmd_gerar}

    try:
        return comandos[args.cmd](settings, args)
    except QualityGateError as e:
        log.error("%s", e)
        return 2
    except (ContratoError, FileNotFoundError, PermissionError) as e:
        log.error("%s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
