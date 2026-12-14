"""UDFs usadas só na transformação. As views gold não dependem delas, então
qualquer cliente SQLite (Power BI via ODBC) consegue lê-las."""

from __future__ import annotations

import math
import re
import sqlite3
import unicodedata
from datetime import datetime

_NUM_BR = re.compile(r"^-?\d{1,3}(\.\d{3})+(,\d+)?$|^-?\d+,\d+$")


def clean_txt(v: object) -> str | None:
    if v is None:
        return None
    s = " ".join(str(v).split())
    return s or None


def norm(v: object) -> str | None:
    # lower() do SQLite só trata ASCII: LIKE '%deb%' nunca casava com 'débito'
    s = clean_txt(v)
    if s is None:
        return None
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


def to_num(v: object) -> float | None:
    s = clean_txt(v)
    if s is None:
        return None
    s = s.replace("R$", "").replace(" ", "")
    if _NUM_BR.match(s):
        s = s.replace(".", "").replace(",", ".")
    try:
        x = float(s)
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def to_int(v: object) -> int | None:
    x = to_num(v)
    if x is None or not x.is_integer():
        return None
    return int(x)


def to_date(v: object) -> str | None:
    s = clean_txt(v)
    if s is None:
        return None
    try:
        return datetime.fromisoformat(s).date().isoformat()
    except ValueError:
        pass
    try:
        return datetime.strptime(s, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def registrar(conn: sqlite3.Connection) -> None:
    for nome, fn in {
        "clean_txt": clean_txt,
        "norm": norm,
        "to_num": to_num,
        "to_int": to_int,
        "to_date": to_date,
    }.items():
        conn.create_function(nome, 1, fn, deterministic=True)


__all__ = ["clean_txt", "norm", "to_num", "to_int", "to_date", "registrar"]
