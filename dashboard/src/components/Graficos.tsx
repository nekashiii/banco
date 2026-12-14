import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { Granularidade, Ponto } from "../dados";
import { moeda, moedaCompacta, rotuloPonto } from "../format";
import { Cartao } from "./Cartao";

const COR = {
  credito: "hsl(var(--credit))",
  debito: "hsl(var(--debit))",
  primaria: "hsl(var(--primary))",
  grade: "hsl(var(--border))",
  texto: "hsl(var(--muted-foreground))",
};

const animar = typeof window !== "undefined" && !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const eixo = { tick: { fontSize: 11, fill: COR.texto }, tickLine: false, axisLine: { stroke: COR.grade } };
const eixoY = { ...eixo, axisLine: false, width: 64, tickFormatter: (v: number) => (v === 0 ? "0" : moedaCompacta(v)) };

interface ItemDica { name?: string | number; value?: number | string; color?: string; dataKey?: string | number; payload?: Ponto }

function Dica({ active, payload, label }: { active?: boolean; payload?: ItemDica[]; label?: string }) {
  if (!active || !payload?.length) return null;
  const ponto = payload[0].payload;
  return (
    <div className="dica">
      {label && <p className="dica-titulo">{rotuloPonto(label, true)}</p>}
      {payload.map((p) => (
        <p key={String(p.dataKey ?? p.name)} className="dica-linha">
          <span className="dica-ponto" style={{ background: p.color }} />
          <span>{p.name}</span>
          <strong>{moeda(Number(p.value))}</strong>
        </p>
      ))}
      {ponto && "qtd" in ponto && (
        <p className="dica-rodape">{ponto.qtd === 0 ? "Sem transações" : `${ponto.qtd} ${ponto.qtd === 1 ? "transação" : "transações"}`}</p>
      )}
    </div>
  );
}

const Vazio = () => <div className="grafico-vazio">Nenhum dado para os filtros selecionados.</div>;

function intervaloTicks(n: number, diario: boolean) {
  if (diario) return 4;
  return n > 26 ? 2 : n > 14 ? 1 : 0;
}

export function Evolucao({ serie, granularidade }: { serie: Ponto[]; granularidade: Granularidade }) {
  const diario = granularidade === "dia";
  const chave = diario ? "acumulado" : "total";
  const pico = serie.reduce<Ponto | null>((a, p) => (!a || p.total > a.total ? p : a), null);
  const resumo = !pico || pico.total === 0 ? undefined
    : diario
      ? `Fechou o mês em ${moeda(serie[serie.length - 1].acumulado)}; maior dia foi ${rotuloPonto(pico.chave, true)}`
      : `Pico em ${rotuloPonto(pico.chave, true)}, com ${moeda(pico.total)}`;

  return (
    <Cartao titulo={diario ? "Evolução diária, acumulado no mês" : "Evolução mensal do total transacionado"} resumo={resumo}>
      <div className="chart-area">
        {serie.every((p) => p.total === 0) ? <Vazio /> : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={serie} margin={{ top: 8, right: 24, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="gradTotal" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={COR.primaria} stopOpacity={0.18} />
                  <stop offset="100%" stopColor={COR.primaria} stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke={COR.grade} vertical={false} />
              <XAxis dataKey="chave" tickFormatter={(c) => rotuloPonto(c)} interval={intervaloTicks(serie.length, diario)} {...eixo} />
              <YAxis {...eixoY} domain={[0, "auto"]} allowDecimals={false} tickCount={5} />
              <Tooltip content={<Dica />} cursor={{ stroke: COR.grade }} />
              <Area isAnimationActive={animar} type="monotone" dataKey={chave}
                name={diario ? "Acumulado" : "Total"} stroke={COR.primaria} strokeWidth={2.25} fill="url(#gradTotal)"
                dot={diario ? false : { r: 3, fill: COR.primaria, strokeWidth: 2, stroke: "#fff" }}
                activeDot={{ r: 5, strokeWidth: 2, stroke: "#fff" }} />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </Cartao>
  );
}

export function MixTransacoes({ credito, debito }: { credito: number; debito: number }) {
  const total = credito + debito;
  const dados = [
    { name: "Crédito", value: credito, cor: COR.credito },
    { name: "Débito", value: debito, cor: COR.debito },
  ];
  const pct = (v: number) => (total ? `${((v / total) * 100).toFixed(1).replace(".", ",")}%` : "0%");
  const saldo = credito - debito;
  const resumo = total === 0 ? undefined
    : saldo >= 0 ? `Entradas superam saídas em ${moeda(saldo)}` : `Saídas superam entradas em ${moeda(-saldo)}`;

  return (
    <Cartao titulo="Mix de transações" resumo={resumo}>
      <div className="chart-area mix">
        {total === 0 ? <Vazio /> : (
          <>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie isAnimationActive={animar} data={dados} dataKey="value" innerRadius={78} outerRadius={100}
                  paddingAngle={2} cornerRadius={4} stroke="none" startAngle={90} endAngle={-270}>
                  {dados.map((d) => <Cell key={d.name} fill={d.cor} />)}
                </Pie>
                <Tooltip content={<Dica />} />
              </PieChart>
            </ResponsiveContainer>
            <div className="mix-centro">
              <span>Total</span>
              <strong>{moedaCompacta(total)}</strong>
            </div>
          </>
        )}
      </div>
      <div className="mix-legenda">
        {dados.map((d) => (
          <div key={d.name}>
            <span className="dica-ponto" style={{ background: d.cor }} />
            <span>{d.name}</span>
            <strong>{pct(d.value)}</strong>
          </div>
        ))}
      </div>
    </Cartao>
  );
}

export function CreditoDebito({ serie, granularidade }: { serie: Ponto[]; granularidade: Granularidade }) {
  const diario = granularidade === "dia";
  const ativos = serie.filter((p) => p.qtd > 0);
  const positivos = ativos.filter((p) => p.credito >= p.debito).length;
  const unidade = diario ? (ativos.length === 1 ? "dia com movimento" : "dias com movimento") : ativos.length === 1 ? "mês" : "meses";
  const resumo = ativos.length ? `Saldo positivo em ${positivos} de ${ativos.length} ${unidade}` : undefined;

  return (
    <Cartao titulo={diario ? "Crédito vs débito por dia" : "Crédito vs débito por mês"} resumo={resumo}
      extra={
        <div className="legenda">
          <span><i style={{ background: COR.credito }} />Crédito</span>
          <span><i style={{ background: COR.debito }} />Débito</span>
        </div>
      }>
      <div className="chart-area">
        {ativos.length === 0 ? <Vazio /> : (
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={serie} margin={{ top: 8, right: 24, left: 0, bottom: 0 }} barGap={3}>
              <CartesianGrid stroke={COR.grade} vertical={false} />
              <XAxis dataKey="chave" tickFormatter={(c) => rotuloPonto(c)} interval={intervaloTicks(serie.length, diario)} {...eixo} />
              <YAxis {...eixoY} />
              <Tooltip content={<Dica />} cursor={{ fill: "hsl(var(--muted) / 0.7)" }} />
              <Bar isAnimationActive={animar} dataKey="credito" name="Crédito" fill={COR.credito} radius={[4, 4, 0, 0]} maxBarSize={diario ? 14 : 30} />
              <Bar isAnimationActive={animar} dataKey="debito" name="Débito" fill={COR.debito} radius={[4, 4, 0, 0]} maxBarSize={diario ? 14 : 30} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </Cartao>
  );
}
