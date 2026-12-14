import type { ReactNode } from "react";

interface Props {
  titulo: string;
  resumo?: ReactNode;
  extra?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Cartao({ titulo, resumo, extra, children, className = "" }: Props) {
  return (
    <section className={`cartao ${className}`}>
      <header className="cartao-topo">
        <div>
          <h3>{titulo}</h3>
          {resumo && <p className="cartao-resumo">{resumo}</p>}
        </div>
        {extra}
      </header>
      {children}
    </section>
  );
}
