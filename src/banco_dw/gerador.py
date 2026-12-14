"""Gera os CSVs brutos de um banco fictício, de forma determinística (mesma seed, mesmos arquivos).

O comportamento imita uma carteira de varejo: salário mensal perto do dia 5,
compras com sazonalidade (Black Friday e dezembro), depósitos em poupança e
saldo final coerente com o extrato. Uma fração pequena das linhas sai "suja"
de propósito, nos formatos que a transformação precisa tratar ou rejeitar."""

from __future__ import annotations

import csv
import math
import random
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

CIDADES = [
    ("São Paulo", 30), ("Rio de Janeiro", 17), ("Belo Horizonte", 6), ("Brasília", 7), ("Salvador", 6),
    ("Fortaleza", 6), ("Curitiba", 5), ("Recife", 4), ("Porto Alegre", 4), ("Manaus", 4),
    ("Goiânia", 3), ("Belém", 3), ("Campinas", 3), ("Florianópolis", 2), ("Vitória", 1),
    ("Natal", 2), ("João Pessoa", 2), ("Ribeirão Preto", 2), ("Londrina", 1), ("Uberlândia", 2),
]
NOMES = [
    "Ana", "Beatriz", "Camila", "Carolina", "Daniela", "Fernanda", "Gabriela", "Helena", "Isabela", "Juliana",
    "Larissa", "Letícia", "Luana", "Mariana", "Natália", "Patrícia", "Rafaela", "Sofia", "Thaís", "Vitória",
    "André", "Bruno", "Caio", "Diego", "Eduardo", "Felipe", "Gabriel", "Gustavo", "Henrique", "Igor",
    "João", "Leonardo", "Lucas", "Marcelo", "Matheus", "Pedro", "Rafael", "Rodrigo", "Thiago", "Vinícius",
]
SOBRENOMES = [
    "Silva", "Santos", "Oliveira", "Souza", "Rodrigues", "Ferreira", "Alves", "Pereira", "Lima", "Gomes",
    "Costa", "Ribeiro", "Martins", "Carvalho", "Almeida", "Lopes", "Soares", "Fernandes", "Vieira", "Barbosa",
    "Rocha", "Dias", "Nascimento", "Andrade", "Moreira", "Nunes", "Marques", "Machado", "Mendes", "Freitas",
    "Cardoso", "Ramos", "Gonçalves", "Santana", "Teixeira", "Araújo", "Pinto", "Correia", "Moura", "Campos",
]

SAZONALIDADE = {1: 0.85, 2: 0.9, 3: 1.0, 4: 1.0, 5: 1.05, 6: 1.0, 7: 1.05, 8: 1.0, 9: 0.95, 10: 1.05, 11: 1.2, 12: 1.4}


@dataclass
class Cliente:
    id: int
    nome: str
    idade: int
    cidade: str
    renda: float
    regular: bool
    perfil_gasto: float


@dataclass
class Conta:
    id: int
    cliente: Cliente
    tipo: str


def _dia_util(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def _meses(inicio: date, fim: date):
    a, m = inicio.year, inicio.month
    while (a, m) <= (fim.year, fim.month):
        yield a, m
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)


def _dias_no_mes(a: int, m: int) -> int:
    return ((date(a + (m == 12), m % 12 + 1, 1)) - date(a, m, 1)).days


def _poisson(rng: random.Random, lam: float) -> int:
    limite, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limite:
            return k
        k += 1


def _clientes(rng: random.Random, n: int) -> list[Cliente]:
    cidades, pesos = zip(*CIDADES)
    out = []
    for i in range(1, n + 1):
        idade = int(rng.triangular(18, 82, 36))
        fator_idade = 0.7 + 0.6 * math.exp(-(((idade - 50) / 18) ** 2))
        renda = round(min(max(rng.lognormvariate(math.log(3200), 0.6) * fator_idade, 1412.0), 60000.0), 2)
        out.append(Cliente(
            id=i,
            nome=f"{rng.choice(NOMES)} {rng.choice(SOBRENOMES)} {rng.choice(SOBRENOMES)}",
            idade=idade,
            cidade=rng.choices(cidades, pesos)[0],
            renda=renda,
            regular=rng.random() < 0.85,
            perfil_gasto=rng.uniform(0.75, 1.0),
        ))
    return out


def _contas(rng: random.Random, clientes: list[Cliente]) -> list[Conta]:
    contas, prox = [], 1
    for c in clientes:
        if rng.random() < 0.03:
            continue
        qtd = rng.choices([1, 2, 3], [60, 32, 8])[0]
        tipos = ["corrente" if rng.random() < 0.9 else "poupanca"]
        tipos += [rng.choice(["poupanca", "poupanca", "corrente"]) for _ in range(qtd - 1)]
        for t in tipos:
            contas.append(Conta(prox, c, t))
            prox += 1
    return contas


def _extrato(rng: random.Random, conta: Conta, inicio: date, fim: date) -> list[tuple[date, str, float]]:
    c = conta.cliente
    movs: list[tuple[date, str, float]] = []
    principal = conta.tipo == "corrente"
    for a, m in _meses(inicio, fim):
        dias = _dias_no_mes(a, m)
        no_mes = lambda: date(a, m, rng.randint(1, dias))  # noqa: E731
        saz = SAZONALIDADE[m]
        if principal:
            entrada = 0.0
            if c.regular and rng.random() < 0.96:
                dia = _dia_util(date(a, m, rng.randint(4, 7)))
                entrada = round(c.renda * rng.uniform(0.97, 1.03), 2)
                movs.append((dia, "credito", entrada))
            for _ in range(_poisson(rng, 0.8 if c.regular else 2.5)):
                v = round(rng.lognormvariate(math.log(c.renda * 0.12), 0.7), 2)
                entrada += v
                movs.append((no_mes(), "credito", v))
            if m == 12 and rng.random() < 0.7:
                movs.append((_dia_util(date(a, 12, rng.randint(15, 20))), "credito", round(c.renda * 0.5, 2)))
            orcamento = max(entrada, c.renda) * c.perfil_gasto * saz
            n = max(1, _poisson(rng, 4.5 * saz))
            pesos = [rng.random() ** 1.6 for _ in range(n)]
            total_p = sum(pesos)
            for p in pesos:
                d = no_mes()
                if m == 11 and rng.random() < 0.35:
                    d = date(a, 11, min(dias, 28))
                movs.append((d, "debito", round(max(8.0, orcamento * p / total_p), 2)))
            if rng.random() < 0.012:
                movs.append((no_mes(), "debito", round(c.renda * rng.uniform(1.1, 2.5), 2)))
        else:
            if rng.random() < 0.55:
                movs.append((no_mes(), "credito", round(c.renda * rng.uniform(0.05, 0.2), 2)))
            if rng.random() < 0.12:
                movs.append((no_mes(), "debito", round(c.renda * rng.uniform(0.1, 0.6), 2)))
    return [mv for mv in movs if inicio <= mv[0] <= fim]


def _sujar_valor(rng: random.Random, v: float) -> str:
    r = rng.random()
    if r < 0.06:
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if r < 0.12:
        return f"{v:.2f}".replace(".", ",")
    return f"{v:.2f}"


def _sujar_tipo(rng: random.Random, tipo: str) -> str:
    variantes = {"credito": ["credito", "crédito", "Crédito", "CREDITO", "C", " credito "],
                 "debito": ["debito", "débito", "Débito", "DEBITO", "D", "débito "]}
    return tipo if rng.random() < 0.8 else rng.choice(variantes[tipo])


def _sujar_data(rng: random.Random, d: date) -> str:
    return d.strftime("%d/%m/%Y") if rng.random() < 0.1 else d.isoformat()


def gerar(saida: Path, clientes: int = 500, seed: int = 42,
          inicio: date = date(2025, 1, 1), fim: date = date(2026, 11, 30)) -> dict[str, int]:
    rng = random.Random(seed)
    cs = _clientes(rng, clientes)
    contas = _contas(rng, cs)
    saida.mkdir(parents=True, exist_ok=True)

    linhas_tx: list[list[str]] = []
    saldo_final: dict[int, float] = {}
    prox_tx = 1
    for conta in contas:
        movs = sorted(_extrato(rng, conta, inicio, fim))
        saldo, minimo = 0.0, 0.0
        for d, tipo, v in movs:
            saldo += v if tipo == "credito" else -v
            minimo = min(minimo, saldo)
            linhas_tx.append([str(prox_tx), str(conta.id), _sujar_data(rng, d), _sujar_valor(rng, v), _sujar_tipo(rng, tipo)])
            prox_tx += 1
        saldo_final[conta.id] = round(saldo - minimo + rng.uniform(50, conta.cliente.renda * 1.5), 2)

    rng.shuffle(linhas_tx)
    ruins = max(5, len(linhas_tx) // 250)
    for _ in range(ruins):
        r = rng.random()
        base = list(rng.choice(linhas_tx))
        if r < 0.3:
            linhas_tx.append(base)
        elif r < 0.5:
            linhas_tx.append([str(prox_tx), base[1], base[2], rng.choice(["0", "-15,00", "abc", ""]), base[4]])
        elif r < 0.7:
            linhas_tx.append([str(prox_tx), base[1], rng.choice(["31/02/2025", "2025-13-01", ""]), base[3], base[4]])
        elif r < 0.85:
            linhas_tx.append([str(prox_tx), str(len(contas) + rng.randint(10, 99)), base[2], base[3], base[4]])
        else:
            linhas_tx.append([str(prox_tx), base[1], base[2], base[3], rng.choice(["estorno", "?"])])
        prox_tx += 1

    with (saida / "clientes.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id_cliente", "nome", "idade", "cidade", "renda"])
        for c in cs:
            nome = f"  {c.nome} " if rng.random() < 0.03 else c.nome
            w.writerow([c.id, nome, c.idade, c.cidade, _sujar_valor(rng, c.renda)])
        for c in rng.sample(cs, max(1, clientes // 170)):
            w.writerow([c.id, c.nome, c.idade, c.cidade, f"{c.renda:.2f}"])
        invalidos = [["Registro Sem Idade", "", "Recife", "2500"], ["Registro Idade Errada", "151", "Natal", "3100"],
                     ["Registro Sem Cidade", "40", "", "4200"]]
        for i, linha in enumerate(invalidos[: clientes // 100], start=1):
            w.writerow([clientes + i, *linha])

    with (saida / "contas.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id_conta", "id_cliente", "tipo", "saldo"])
        grafias = {"corrente": ["corrente", "Corrente", "Conta Corrente", "CC"],
                   "poupanca": ["poupanca", "Poupança", "Conta Poupança", "CP"]}
        for ct in contas:
            tipo = ct.tipo if rng.random() < 0.8 else rng.choice(grafias[ct.tipo])
            w.writerow([ct.id, ct.cliente.id, tipo, _sujar_valor(rng, saldo_final[ct.id])])
        for ct in rng.sample(contas, max(1, len(contas) // 300)):
            w.writerow([ct.id, ct.cliente.id, ct.tipo, "0"])
        if len(contas) >= 100:
            w.writerow([len(contas) + 1, clientes + 50, "corrente", "100"])

    with (saida / "transacoes.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id_transacao", "id_conta", "data", "valor", "tipo"])
        w.writerows(linhas_tx)

    return {"clientes": len(cs), "contas": len(contas), "transacoes": len(linhas_tx)}
