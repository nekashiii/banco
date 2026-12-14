"""Snapshot JSON do banco publicado para o dashboard estático.

O dashboard filtra no navegador, então o snapshot leva o grão da transação: qualquer
combinação de filtros soma as mesmas linhas que as views. Para caber na web, as
transações vão em colunas compactas (centavos inteiros, dia como deslocamento a
partir de `dia_zero`, tipo e conta como 0/1) e a cidade vem do cliente."""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path

VERSAO_SCHEMA = 2
COLUNAS_TRANSACAO = ["id", "dia", "cliente", "poupanca", "debito", "centavos", "flags"]


def _linhas(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    cur = conn.execute(sql, params)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur]


def _transacoes(conn: sqlite3.Connection) -> dict:
    (inicio,) = conn.execute("SELECT MIN(data) FROM fato_transacoes").fetchone()
    zero = date.fromisoformat(inicio)
    linhas = []
    for id_, data, id_cliente, tipo_conta, tipo, valor, alto, renda in conn.execute("""
        SELECT id_transacao, data, id_cliente, tipo_conta, tipo_transacao, valor,
               flag_valor_alto, flag_valor_maior_que_renda
        FROM vw_alertas_transacao ORDER BY data, id_transacao"""):
        linhas.append([
            id_, (date.fromisoformat(data) - zero).days, id_cliente,
            int(tipo_conta == "poupanca"), int(tipo == "debito"), round(valor * 100), alto | (renda << 1),
        ])
    return {"dia_zero": inicio, "colunas": COLUNAS_TRANSACAO, "linhas": linhas}


def montar(conn: sqlite3.Connection) -> dict:
    run = _linhas(conn, "SELECT * FROM meta_execucoes ORDER BY iniciado_em DESC LIMIT 1")[0]
    contagens = json.loads(run.pop("contagens_json") or "{}")

    return {
        "versao_schema": VERSAO_SCHEMA,
        "execucao": run,
        "linhagem": contagens,
        "qualidade": _linhas(conn, """
            SELECT teste, severidade, status, violacoes, descricao
            FROM meta_qualidade WHERE run_id = ?
            ORDER BY CASE status WHEN 'FAIL' THEN 0 WHEN 'WARN' THEN 1 ELSE 2 END, teste""", (run["run_id"],)),
        "rejeicoes": _linhas(conn, """
            SELECT entidade, motivo, COUNT(*) AS qtd FROM rej_registros
            GROUP BY 1, 2 ORDER BY 3 DESC"""),
        "parametros": {r["chave"]: r["valor"] for r in _linhas(conn, "SELECT chave, valor FROM cfg_parametros")},
        "clientes": _linhas(conn, """
            SELECT c.id_cliente, c.nome, c.cidade, c.idade, c.renda_mensal,
                   a.ultima_data, a.dias_sem_transacao, a.ativo_30d, a.ativo_90d
            FROM dim_clientes c JOIN vw_clientes_ativos a USING (id_cliente)
            ORDER BY c.id_cliente"""),
        "transacoes": _transacoes(conn),
    }


def exportar(conn: sqlite3.Connection, destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(montar(conn), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return destino
