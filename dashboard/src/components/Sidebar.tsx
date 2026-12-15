import { X } from "lucide-react";
import type { ReactNode } from "react";
import { mesCurto, mesLongo } from "../format";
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

export function Marca({ tamanho = 28 }: { tamanho?: number }) {
  return (
    <svg width={tamanho} height={tamanho} viewBox="0 0 32 32" aria-hidden="true">
      <path d="M2.5 15a12.5 12.5 0 0 1 25 0z" fill="hsl(214 90% 58%)" />
      <path d="M4.5 17.5h25a12.5 12.5 0 0 1-25 0z" fill="hsl(46 100% 50%)" />
    </svg>
  );
}

function Grupo({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <fieldset className="grupo">
      <legend>{titulo}</legend>
      {children}
    </fieldset>
  );
}

function Segmentos({ valor, opcoes, onChange }: {
  valor: string; opcoes: [string, string][]; onChange: (v: string) => void;
}) {
  return (
    <div className="segmentos">
      {opcoes.map(([v, rotulo]) => (
        <button key={v} type="button" aria-pressed={valor === v} onClick={() => onChange(v)}>{rotulo}</button>
      ))}
    </div>
  );
}

export function Sidebar({ anos, anosMeses, cidades, filtros, aberta, onFechar, onChange }: Props) {
  const set = (k: keyof Filtros) => (v: string) => onChange({ ...filtros, [k]: v });
  const ativos = Object.values(filtros).filter(Boolean).length;
  const disponiveis = new Set(anosMeses);
  const meses = Array.from({ length: 12 }, (_, i) => `${filtros.ano}-${String(i + 1).padStart(2, "0")}`);

  return (
    <aside className={`sidebar ${aberta ? "aberta" : ""}`} aria-label="Filtros">
      <div className="sidebar-topo">
        <Marca />
        <span className="sidebar-nome">Banco DW</span>
        <button type="button" className="sidebar-fechar" onClick={onFechar} aria-label="Fechar filtros"><X size={20} /></button>
      </div>

      <div className="sidebar-corpo">
        <div className="sidebar-recorte">
          <span>{ativos ? `${ativos} ${ativos === 1 ? "filtro aplicado" : "filtros aplicados"}` : "Mostrando tudo"}</span>
          {ativos > 0 && <button type="button" onClick={() => onChange(SEM_FILTRO)}>Limpar</button>}
        </div>

        <Grupo titulo="Ano">
          <Segmentos valor={filtros.ano} opcoes={[["", "Todos"], ...anos.map((a): [string, string] => [a, a])]}
            onChange={(v) => onChange({ ...filtros, ano: v, anoMes: v && filtros.anoMes.startsWith(v) ? filtros.anoMes : "" })} />
        </Grupo>

        <Grupo titulo="Mês">
          {filtros.ano ? (
            <div className="meses">
              {meses.map((m) => (
                <button key={m} type="button" disabled={!disponiveis.has(m)} aria-pressed={filtros.anoMes === m}
                  title={mesLongo(m)} onClick={() => set("anoMes")(filtros.anoMes === m ? "" : m)}>
                  {mesCurto(m)}
                </button>
              ))}
            </div>
          ) : (
            <p className="grupo-dica">Escolha um ano para abrir os meses dia a dia.</p>
          )}
        </Grupo>

        <Grupo titulo="Cidade">
          <select className={filtros.cidade ? "ativo" : ""} value={filtros.cidade} onChange={(e) => set("cidade")(e.target.value)}>
            <option value="">Todas as cidades</option>
            {cidades.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </Grupo>

        <Grupo titulo="Conta">
          <Segmentos valor={filtros.conta} onChange={set("conta")}
            opcoes={[["", "Todas"], ["corrente", "Corrente"], ["poupanca", "Poupança"]]} />
        </Grupo>

        <Grupo titulo="Transação">
          <Segmentos valor={filtros.tipo} onChange={set("tipo")}
            opcoes={[["", "Todas"], ["credito", "Crédito"], ["debito", "Débito"]]} />
        </Grupo>
      </div>

      <p className="sidebar-rodape">Dados fictícios, gerados para portfólio.</p>
    </aside>
  );
}
