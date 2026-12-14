const brl = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const brl0 = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const brlCompacto = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL", notation: "compact", maximumFractionDigits: 2 });
const inteiro = new Intl.NumberFormat("pt-BR");
const pct = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 0 });

const MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const MESES_LONGOS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
  "agosto", "setembro", "outubro", "novembro", "dezembro"];

export const moeda = (v: number) => brl.format(v);
export const moedaKpi = (v: number) => (Math.abs(v) >= 1e6 ? brlCompacto.format(v) : brl.format(v));
export const moedaRedonda = (v: number) => brl0.format(v);
export const moedaCompacta = (v: number) => brlCompacto.format(v);
export const numero = (v: number) => inteiro.format(v);
export const percentual = (v: number) => pct.format(v);

export function mesCurto(anoMes: string, comAno = false) {
  const [a, m] = anoMes.split("-");
  const nome = MESES[Number(m) - 1];
  return comAno ? `${nome} ${a.slice(2)}` : nome;
}

export function mesLongo(anoMes: string) {
  const [a, m] = anoMes.split("-");
  return `${MESES_LONGOS[Number(m) - 1]} de ${a}`;
}

export function dataCurta(iso: string) {
  const [a, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${a}`;
}

export function dataHora(iso: string) {
  return new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

export const rotuloMes = (anoMes: string) => {
  const [a, m] = anoMes.split("-");
  const nome = MESES[Number(m) - 1];
  return `${nome.charAt(0).toUpperCase()}${nome.slice(1)} ${a}`;
};

export const capitalizar = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

export const nomeConta = (t: string) => (t === "poupanca" ? "Poupança" : capitalizar(t));
export const nomeTipo = (t: string) => (t === "credito" ? "Crédito" : t === "debito" ? "Débito" : capitalizar(t));

export function rotuloPonto(chave: string, longo = false) {
  const [a, m, d] = chave.split("-");
  const mes = MESES[Number(m) - 1];
  if (d) return longo ? `${Number(d)} de ${MESES_LONGOS[Number(m) - 1]}` : d;
  return longo ? `${mes.charAt(0).toUpperCase()}${mes.slice(1)} ${a}` : `${mes.charAt(0).toUpperCase()}${mes.slice(1)} ${a.slice(2)}`;
}
