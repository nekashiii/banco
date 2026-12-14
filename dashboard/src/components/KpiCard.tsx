interface Props {
  titulo: string;
  valor: string;
  detalhe?: string;
  tendencia: number[];
  variante?: "padrao" | "credito" | "debito";
}

function Faisca({ valores }: { valores: number[] }) {
  if (valores.length < 2) return <div className="faisca" />;
  const w = 120;
  const h = 36;
  const max = Math.max(...valores);
  const min = Math.min(...valores);
  const y = (v: number) => (max === min ? h / 2 : h - 3 - ((v - min) / (max - min)) * (h - 6));
  const pts = valores.map((v, i) => `${(i / (valores.length - 1)) * w},${y(v)}`);
  return (
    <svg className="faisca" viewBox={`0 0 ${w} ${h}`} preserveAspectRatio="none" aria-hidden="true">
      <path d={`M0,${h} L${pts.join(" L")} L${w},${h} Z`} className="faisca-area" />
      <polyline points={pts.join(" ")} className="faisca-linha" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

export function KpiCard({ titulo, valor, detalhe, tendencia, variante = "padrao" }: Props) {
  return (
    <div className={`kpi kpi-${variante}`}>
      <p className="kpi-titulo">{titulo}</p>
      <p className="kpi-valor">{valor}</p>
      <div className="kpi-rodape">
        <span>{detalhe}</span>
        <Faisca valores={tendencia} />
      </div>
    </div>
  );
}
