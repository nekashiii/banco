from __future__ import annotations

import csv
import logging
import sqlite3
from pathlib import Path

log = logging.getLogger(__name__)


class ContratoError(Exception):
    pass


def carregar_entidade(
    conn: sqlite3.Connection, raw_dir: Path, entidade: str, colunas: tuple[str, ...]
) -> int:
    path = raw_dir / f"{entidade}.csv"
    if not path.is_file():
        raise ContratoError(f"Arquivo de entrada não encontrado: {path}")

    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        try:
            header = [h.strip() for h in next(reader)]
        except StopIteration:
            raise ContratoError(f"{path.name}: arquivo vazio (sem cabeçalho)") from None

        faltando = [c for c in colunas if c not in header]
        if faltando:
            raise ContratoError(f"{path.name}: colunas obrigatórias ausentes: {faltando}")
        extras = [h for h in header if h not in colunas]
        if extras:
            log.warning("%s: colunas fora do contrato serão ignoradas: %s", path.name, extras)

        idx = [header.index(c) for c in colunas]

        def linhas():
            for row in reader:
                if not any(cell.strip() for cell in row):
                    continue
                row = row + [""] * (len(header) - len(row))
                yield (*(row[i] for i in idx), path.name, reader.line_num)

        placeholders = ", ".join("?" * (len(colunas) + 2))
        cur = conn.executemany(
            f"INSERT INTO stg_{entidade} ({', '.join(colunas)}, _arquivo, _linha) "
            f"VALUES ({placeholders})",
            linhas(),
        )
    return cur.rowcount


def carregar_staging(
    conn: sqlite3.Connection, raw_dir: Path, contratos: dict[str, tuple[str, ...]]
) -> dict[str, int]:
    contagens = {}
    for entidade, colunas in contratos.items():
        contagens[entidade] = carregar_entidade(conn, raw_dir, entidade, colunas)
        log.info("staging %-11s %6d linhas", entidade, contagens[entidade])
    return contagens
