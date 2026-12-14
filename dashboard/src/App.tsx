import { Menu, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { Alertas } from "./components/Alertas";
import { CreditoDebito, Evolucao, MixTransacoes } from "./components/Graficos";
import { KpiCard } from "./components/KpiCard";
import { Qualidade } from "./components/Qualidade";
import { Ranking } from "./components/Ranking";
import { Sidebar } from "./components/Sidebar";
import { useSnapshot, useVisao } from "./dados";
import { dataHora, mesLongo, moeda, moedaKpi, numero, percentual } from "./format";
import { SEM_FILTRO, type Filtros, type Snapshot } from "./types";

const CHAVES = Object.keys(SEM_FILTRO) as (keyof Filtros)[];

function filtrosDaUrl(): Filtros {
  const q = new URLSearchParams(location.search);
  return Object.fromEntries(CHAVES.map((k) => [k, q.get(k) ?? ""])) as unknown as Filtros;
}

function descreverRecorte(f: Filtros) {
  const partes: string[] = [];
  if (f.anoMes) partes.push(mesLongo(f.anoMes));
  else if (f.ano) partes.push(f.ano);
  if (f.cidade) partes.push(f.cidade);
  if (f.conta) partes.push(f.conta === "poupanca" ? "contas poupança" : "contas correntes");
  if (f.tipo) partes.push(f.tipo === "credito" ? "só créditos" : "só débitos");
  const texto = partes.join(", ");
  return texto ? texto.charAt(0).toUpperCase() + texto.slice(1) : "Todo o histórico";
}

function Dashboard({ snapshot }: { snapshot: Snapshot }) {
  const [filtros, setFiltros] = useState<Filtros>(filtrosDaUrl);
  const [menuAberto, setMenuAberto] = useState(false);
  const v = useVisao(snapshot, filtros);
  const { kpis, serie } = v;

  useEffect(() => {
    const q = new URLSearchParams(Object.entries(filtros).filter(([, x]) => x));
    history.replaceState(null, "", q.size ? `?${q}` : location.pathname);
  }, [filtros]);

  const gateOk = snapshot.qualidade.every((q) => q.status !== "FAIL");
  const atualizado = snapshot.execucao.finalizado_em ?? snapshot.execucao.iniciado_em;
  const share = (x: number) => (kpis.totalTransacionado ? `${percentual(x / kpis.totalTransacionado)} do total` : "");
  const diario = v.granularidade === "dia";
  const tendencia = (k: "total" | "credito" | "debito") => serie.map((p) => (diario ? p.acumulado : p[k]));

  return (
    <div className="app">
      <Sidebar {...v.opcoes} filtros={filtros} onChange={setFiltros}
        aberta={menuAberto} onFechar={() => setMenuAberto(false)} />
      {menuAberto && <div className="sombra" onClick={() => setMenuAberto(false)} />}

      <main className="main">
        <header className="cabecalho">
          <div className="cabecalho-titulo">
            <button type="button" className="botao-menu" onClick={() => setMenuAberto(true)} aria-label="Abrir filtros">
              <Menu size={20} />
            </button>
            <div>
              <h1>Dashboard Financeiro</h1>
              <p>{descreverRecorte(filtros)}, {numero(v.totalRegistros)} {v.totalRegistros === 1 ? "transação" : "transações"}</p>
            </div>
          </div>
          <div className="cabecalho-status">
            {gateOk && <span className="pill-ok"><ShieldCheck size={14} />Dados validados</span>}
            <span className="atualizacao">Atualizado em <strong>{dataHora(atualizado)}</strong></span>
          </div>
        </header>

        <section className="grade-kpis">
          <KpiCard titulo="Total transacionado" valor={moedaKpi(kpis.totalTransacionado)}
            detalhe={`${numero(v.totalRegistros)} transações`} tendencia={tendencia("total")} />
          <KpiCard titulo="Total crédito" valor={moedaKpi(kpis.totalCredito)} variante="credito"
            detalhe={share(kpis.totalCredito)} tendencia={tendencia("credito")} />
          <KpiCard titulo="Total débito" valor={moedaKpi(kpis.totalDebito)} variante="debito"
            detalhe={share(kpis.totalDebito)} tendencia={tendencia("debito")} />
          <KpiCard titulo="Ticket médio" valor={moeda(kpis.ticketMedio)} detalhe="por transação"
            tendencia={serie.filter((p) => p.qtd).map((p) => p.total / p.qtd)} />
        </section>

        <section className="grade-2-1">
          <Evolucao serie={serie} granularidade={v.granularidade} />
          <MixTransacoes credito={kpis.totalCredito} debito={kpis.totalDebito} />
        </section>

        <CreditoDebito serie={serie} granularidade={v.granularidade} />
        <Ranking dados={v.ranking} />

        <section className="grade-1-1">
          <Alertas alertas={v.alertas} limite={snapshot.parametros.limite_valor_alto} />
          <Qualidade snapshot={snapshot} />
        </section>
      </main>
    </div>
  );
}

export default function App() {
  const carga = useSnapshot();
  if (carga.estado === "carregando") return <div className="estado"><div className="spinner" />Carregando dados…</div>;
  if (carga.estado === "erro")
    return (
      <div className="estado">
        <h1>Não foi possível carregar os dados</h1>
        <p>{carga.mensagem}</p>
        <p>Gere o arquivo com <code>banco-dw export --json dashboard/public/data/dashboard.json</code>.</p>
      </div>
    );
  return <Dashboard snapshot={carga.snapshot} />;
}
