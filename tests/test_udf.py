import pytest

from banco_dw.udf import clean_txt, norm, to_date, to_int, to_num


@pytest.mark.parametrize("entrada, esperado", [
    ("  Ana   Souza ", "Ana Souza"),
    ("", None),
    ("   ", None),
    (None, None),
])
def test_clean_txt(entrada, esperado):
    assert clean_txt(entrada) == esperado


@pytest.mark.parametrize("entrada", ["débito", "DÉBITO", " Debito ", "debito"])
def test_norm_remove_acento_e_caixa(entrada):
    assert norm(entrada) == "debito"


@pytest.mark.parametrize("entrada, esperado", [
    ("1234.56", 1234.56),
    ("1234,56", 1234.56),
    ("1.234,56", 1234.56),
    ("R$ 2.000,00", 2000.0),
    ("1.234.567", 1234567.0),
    ("-10.5", -10.5),
    ("abc", None),
    ("nan", None),
    ("inf", None),
    ("", None),
])
def test_to_num(entrada, esperado):
    assert to_num(entrada) == esperado


@pytest.mark.parametrize("entrada, esperado", [("42", 42), ("42.0", 42), ("42.5", None), ("x", None)])
def test_to_int(entrada, esperado):
    assert to_int(entrada) == esperado


@pytest.mark.parametrize("entrada, esperado", [
    ("2025-01-10", "2025-01-10"),
    ("2025-01-10 13:45:00", "2025-01-10"),
    ("15/02/2025", "2025-02-15"),
    ("2025-02-30", None),
    ("ontem", None),
    (None, None),
])
def test_to_date(entrada, esperado):
    assert to_date(entrada) == esperado
