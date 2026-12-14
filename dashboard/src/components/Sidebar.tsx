import { RotateCcw, X } from "lucide-react";
import type { ReactNode } from "react";
import { mesLongo, nomeConta, nomeTipo } from "../format";
import { SEM_FILTRO, type Filtros } from "../types";

interface Props {
  anos: string[];
  anosMeses: string[];
  cidades: string[];
  filtros: Filtros;
  aberta: boolean;
  onFechar: () => void;
  onChange: (f: Filtros) => void;
}

function Campo({ rotulo, valor, onChange, children }: {
  rotulo: string; valor: string; onChange: (v: string) => void; children: ReactNode;
}) {
  return (
    <label className={`campo ${valor ? "ativo" : ""}`}>
      <span className="campo-rotulo">{rotulo}</span>
      <select value={valor} onChange={(e) => onChange(e.target.value)}>{children}</select>
    </label>
  );
}

export function Sidebar({ anos, anosMeses, cidades, filtros, aberta, onFechar, onChange }: Props) {
  const set = (k: keyof Filtros) => (v: string) => onChange({ ...filtros, [k]: v });
  const ativos = Object.values(filtros).filter(Boolean).length;

  return (
    <aside className={`sidebar ${aberta ? "aberta" : ""}`} aria-label="Filtros">
      <div className="sidebar-topo">
        <svg className="logo" width="34" height="34" viewBox="0 0 32 32" aria-hidden="true">
          <rect width="32" height="32" rx="8" fill="hsl(214 90% 30%)" />
          <rect x="7" y="9" width="11" height="6" rx="2" fill="hsl(214 90% 62%)" />
          <rect x="7" y="18" width="18" height="6" rx="2" fill="hsl(46 100% 50%)" />
        </svg>
        <div>
          <h2>Banco DW</h2>
          <p>Dashboard financeiro</p>
        </div>
        <button type="button" className="sidebar-fechar" onClick={onFechar} aria-label="Fechar filtros"><X size={20} /></button>
      </div>

      <div className="sidebar-corpo">
        <p className="sidebar-secao">Filtros</p>
        <Campo rotulo="Ano" valor={filtros.ano}
          onChange={(v) => onChange({ ...filtros, ano: v, anoMes: v && !filtros.anoMes.startsWith(v) ? "" : filtros.anoMes })}>
          <option value="">Todos</option>
          {anos.map((a) => <option key={a} value={a}>{a}</option>)}
        </Campo>
        <Campo rotulo="Período" valor={filtros.anoMes} onChange={set("anoMes")}>
          <option value="">Todos</option>
          {anosMeses.filter((m) => !filtros.ano || m.startsWith(filtros.ano)).map((m) => (
            <option key={m} value={m}>{mesLongo(m).replace(/^./, (c) => c.toUpperCase())}</option>
          ))}
        </Campo>
        <Campo rotulo="Cidade" valor={filtros.cidade} onChange={set("cidade")}>
          <option value="">Todas</option>
          {cidades.map((c) => <option key={c} value={c}>{c}</option>)}
        </Campo>
        <Campo rotulo="Tipo de conta" valor={filtros.conta} onChange={set("conta")}>
          <option value="">Todas</option>
          {["corrente", "poupanca"].map((c) => <option key={c} value={c}>{nomeConta(c)}</option>)}
        </Campo>
        <Campo rotulo="Tipo de transação" valor={filtros.tipo} onChange={set("tipo")}>
          <option value="">Todas</option>
          {["credito", "debito"].map((t) => <option key={t} value={t}>{nomeTipo(t)}</option>)}
        </Campo>

        {ativos > 0 && (
          <button type="button" className="limpar" onClick={() => onChange(SEM_FILTRO)}>
            <RotateCcw size={14} />Limpar {ativos} {ativos === 1 ? "filtro" : "filtros"}
          </button>
        )}
      </div>

      <div className="sidebar-rodape">Dados fictícios gerados pelo pipeline <code>banco-dw</code></div>
    </aside>
  );
}
