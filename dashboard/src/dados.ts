import { useEffect, useMemo, useState } from "react";
import type { Cliente, Filtros, Snapshot, SnapshotBruto, Transacao } from "./types";

export type Carga =
  | { estado: "carregando" }
  | { estado: "erro"; mensagem: string }
  | { estado: "pronto"; snapshot: Snapshot };

function decodificar(bruto: SnapshotBruto): Snapshot {
  const { dia_zero, colunas, linhas } = bruto.transacoes;
  const i = Object.fromEntries(colunas.map((c, n) => [c, n]));
  const cidades = new Map(bruto.clientes.map((c) => [c.id_cliente, c.cidade]));
  const base = Date.parse(`${dia_zero}T00:00:00Z`);
  const datas = new Map<number, string>();
  const dataDe = (dia: number) => {
    let s = datas.get(dia);
    if (!s) datas.set(dia, (s = new Date(base + dia * 86_400_000).toISOString().slice(0, 10)));
    return s;
  };
  const transacoes: Transacao[] = linhas.map((r) => {
    const data = dataDe(r[i.dia]);
    return {
      id_transacao: r[i.id],
      data,
      ano: Number(data.slice(0, 4)),
      ano_mes: data.slice(0, 7),
      tipo: r[i.debito] ? "debito" : "credito",
      valor: r[i.centavos] / 100,
      id_conta: 0,
      tipo_conta: r[i.poupanca] ? "poupanca" : "corrente",
      id_cliente: r[i.cliente],
      cidade: cidades.get(r[i.cliente]) ?? "",
      flag_valor_alto: (r[i.flags] & 1) as 0 | 1,
      flag_valor_maior_que_renda: ((r[i.flags] >> 1) & 1) as 0 | 1,
    };
  });
  return { ...bruto, transacoes };
}

export function useSnapshot(url = "/data/dashboard.json"): Carga {
  const [carga, setCarga] = useState<Carga>({ estado: "carregando" });
  useEffect(() => {
    const ctrl = new AbortController();
    fetch(url, { signal: ctrl.signal })
      .then((r) => {
        if (!r.ok) throw new Error(`${url} respondeu ${r.status}`);
        return r.json() as Promise<SnapshotBruto>;
      })
      .then((bruto) => setCarga({ estado: "pronto", snapshot: decodificar(bruto) }))
      .catch((e: Error) => {
        if (e.name !== "AbortError") setCarga({ estado: "erro", mensagem: e.message });
      });
    return () => ctrl.abort();
  }, [url]);
  return carga;
}

export type Granularidade = "mes" | "dia";

export interface Ponto {
  chave: string;
  total: number;
  credito: number;
  debito: number;
  qtd: number;
  acumulado: number;
}

export interface LinhaRanking {
  cliente: Cliente;
  totalTransacionado: number;
  qtdTransacoes: number;
  ticketMedio: number;
}

function casa(t: Transacao, f: Filtros) {
  return (
    (!f.ano || String(t.ano) === f.ano) &&
    (!f.anoMes || t.ano_mes === f.anoMes) &&
    (!f.cidade || t.cidade === f.cidade) &&
    (!f.conta || t.tipo_conta === f.conta) &&
    (!f.tipo || t.tipo === f.tipo)
  );
}

export function useVisao(s: Snapshot, f: Filtros) {
  const opcoes = useMemo(() => {
    const uniq = (xs: string[]) => [...new Set(xs)].sort((a, b) => a.localeCompare(b, "pt-BR"));
    return {
      anos: uniq(s.transacoes.map((t) => String(t.ano))),
      anosMeses: uniq(s.transacoes.map((t) => t.ano_mes)),
      cidades: uniq(s.transacoes.map((t) => t.cidade)),
    };
  }, [s]);

  return useMemo(() => {
    const clientes = new Map(s.clientes.map((c) => [c.id_cliente, c]));
    const filtradas = s.transacoes.filter((t) => casa(t, f));

    let credito = 0;
    let debito = 0;
    const granularidade: Granularidade = f.anoMes ? "dia" : "mes";
    const pontos = new Map<string, Ponto>();
    if (granularidade === "dia") {
      const [a, m] = f.anoMes.split("-").map(Number);
      const dias = new Date(a, m, 0).getDate();
      for (let d = 1; d <= dias; d++) {
        const chave = `${f.anoMes}-${String(d).padStart(2, "0")}`;
        pontos.set(chave, { chave, total: 0, credito: 0, debito: 0, qtd: 0, acumulado: 0 });
      }
    }
    const porCliente = new Map<number, { total: number; qtd: number }>();

    for (const t of filtradas) {
      if (t.tipo === "credito") credito += t.valor;
      else debito += t.valor;

      const chave = granularidade === "dia" ? t.data.slice(0, 10) : t.ano_mes;
      const p = pontos.get(chave) ?? { chave, total: 0, credito: 0, debito: 0, qtd: 0, acumulado: 0 };
      p.total += t.valor;
      p[t.tipo] += t.valor;
      p.qtd += 1;
      pontos.set(chave, p);

      const c = porCliente.get(t.id_cliente) ?? { total: 0, qtd: 0 };
      c.total += t.valor;
      c.qtd += 1;
      porCliente.set(t.id_cliente, c);
    }

    const total = credito + debito;
    let soma = 0;
    const serie = [...pontos.values()]
      .sort((a, b) => a.chave.localeCompare(b.chave))
      .map((p) => ({ ...p, acumulado: (soma += p.total) }));
    const ranking: LinhaRanking[] = [...porCliente.entries()]
      .map(([id, c]) => ({
        cliente: clientes.get(id)!,
        totalTransacionado: c.total,
        qtdTransacoes: c.qtd,
        ticketMedio: c.total / c.qtd,
      }))
      .sort((a, b) => b.totalTransacionado - a.totalTransacionado);

    const alertas = filtradas
      .filter((t) => t.flag_valor_alto || t.flag_valor_maior_que_renda)
      .sort((a, b) => b.valor - a.valor)
      .map((t) => ({ transacao: t, cliente: clientes.get(t.id_cliente)! }));

    return {
      opcoes,
      totalRegistros: filtradas.length,
      kpis: {
        totalTransacionado: total,
        totalCredito: credito,
        totalDebito: debito,
        ticketMedio: filtradas.length ? total / filtradas.length : 0,
      },
      granularidade,
      serie,
      ranking,
      alertas,
    };
  }, [s, f, opcoes]);
}
