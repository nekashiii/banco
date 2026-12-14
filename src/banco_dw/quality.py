"""Cada sql/tests/*.sql devolve as linhas que violam a regra; zero linhas = PASS.
Cabeçalho opcional: `-- severity: error|warn` e `-- descricao: ...`."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)

SEVERIDADES = ("error", "warn")


@dataclass(frozen=True)
class Teste:
    nome: str
    severidade: str
    descricao: str
    sql: str


@dataclass(frozen=True)
class Resultado:
    teste: Teste
    violacoes: int
    amostra: list[tuple] = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.violacoes == 0:
            return "PASS"
        return "FAIL" if self.teste.severidade == "error" else "WARN"


class QualityGateError(Exception):
    def __init__(self, falhas: list[Resultado]):
        self.falhas = falhas
        nomes = ", ".join(r.teste.nome for r in falhas)
        super().__init__(f"{len(falhas)} teste(s) de qualidade com severidade error falharam: {nomes}")


def carregar_testes(diretorio: Path) -> list[Teste]:
    testes = []
    for path in sorted(diretorio.glob("*.sql")):
        texto = path.read_text(encoding="utf-8")
        meta = {}
        for linha in texto.splitlines():
            linha = linha.strip()
            if not linha.startswith("--"):
                break
            chave, sep, valor = linha.removeprefix("--").partition(":")
            if sep:
                meta[chave.strip().lower()] = valor.strip()
        severidade = meta.get("severity", "error")
        if severidade not in SEVERIDADES:
            raise ValueError(f"{path.name}: severity inválida {severidade!r}")
        testes.append(Teste(path.stem, severidade, meta.get("descricao", ""), texto.strip().rstrip(";")))
    return testes


def executar(conn: sqlite3.Connection, testes: list[Teste]) -> list[Resultado]:
    resultados = []
    for t in testes:
        linhas = conn.execute(t.sql).fetchall()
        r = Resultado(t, len(linhas), linhas[:5])
        resultados.append(r)
        nivel = {"PASS": logging.INFO, "WARN": logging.WARNING, "FAIL": logging.ERROR}[r.status]
        log.log(nivel, "[%s] %-26s %d violação(ões)", r.status, t.nome, r.violacoes)
        for amostra in r.amostra if r.violacoes else []:
            log.log(nivel, "       %s", amostra)
    return resultados
