import { TrendingUp, User } from "lucide-react";
import type { LinhaRanking } from "../dados";
import { moeda, percentual } from "../format";
import { Cartao } from "./Cartao";

export function Ranking({ dados }: { dados: LinhaRanking[] }) {
  const top = dados.slice(0, 10);
  const total = dados.reduce((a, l) => a + l.totalTransacionado, 0);
  const doTop = top.reduce((a, l) => a + l.totalTransacionado, 0);
  const resumo = dados.length > 10 ? `Os 10 maiores concentram ${percentual(doTop / total)} do volume` : undefined;
  return (
    <Cartao titulo="Ranking de clientes" resumo={resumo}>
      <div className="tabela-moldura">
        <table className="tabela">
          <thead>
            <tr>
              <th className="centro">#</th>
              <th>Cliente</th>
              <th>Cidade</th>
              <th className="direita">Total transacionado</th>
              <th className="direita">Ticket médio</th>
              <th className="centro">Transações</th>
            </tr>
          </thead>
          <tbody>
            {top.map((l, i) => (
              <tr key={l.cliente.id_cliente}>
                <td className="centro">
                  {i < 3 ? <span className={`medalha medalha-${i + 1}`}>{i + 1}</span> : <span className="pos">{i + 1}</span>}
                </td>
                <td>
                  <div className="cliente">
                    <span className="avatar"><User size={16} /></span>
                    <span className="cliente-nome">{l.cliente.nome}</span>
                  </div>
                </td>
                <td className="suave">{l.cliente.cidade}</td>
                <td className="direita forte">{moeda(l.totalTransacionado)}</td>
                <td className="direita">
                  <span className="ticket"><TrendingUp size={13} />{moeda(l.ticketMedio)}</span>
                </td>
                <td className="centro"><span className="badge badge-contorno">{l.qtdTransacoes}</span></td>
              </tr>
            ))}
            {top.length === 0 && (
              <tr><td colSpan={6} className="vazio">Nenhum dado encontrado para os filtros selecionados.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </Cartao>
  );
}
