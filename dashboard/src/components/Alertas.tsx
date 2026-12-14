import { AlertTriangle } from "lucide-react";
import { dataCurta, moeda, moedaRedonda, nomeConta } from "../format";
import type { Cliente, Transacao } from "../types";
import { Cartao } from "./Cartao";

interface Props {
  alertas: { transacao: Transacao; cliente: Cliente }[];
  limite: number;
}

export function Alertas({ alertas, limite }: Props) {
  return (
    <Cartao titulo="Transações em alerta"
      resumo={`A partir de ${moedaRedonda(limite)} ou acima da renda mensal do cliente`}
      extra={<span className="badge badge-alerta">{alertas.length}</span>}>
      {alertas.length === 0 ? (
        <p className="vazio">Nenhuma transação fora do padrão nos filtros selecionados.</p>
      ) : (
        <ul className="alertas">
          {alertas.slice(0, 6).map(({ transacao: t, cliente }) => (
            <li key={t.id_transacao}>
              <span className="alerta-icone"><AlertTriangle size={15} /></span>
              <div className="alerta-info">
                <p className="alerta-nome">{cliente.nome}</p>
                <p className="alerta-meta">
                  {dataCurta(t.data)}, {nomeConta(t.tipo_conta).toLowerCase()}
                  {t.flag_valor_alto === 1 && <span className="tag">Valor alto</span>}
                  {t.flag_valor_maior_que_renda === 1 && <span className="tag">Acima da renda</span>}
                </p>
              </div>
              <span className={`alerta-valor ${t.tipo}`}>{t.tipo === "debito" ? "−" : "+"}{moeda(t.valor)}</span>
            </li>
          ))}
        </ul>
      )}
      {alertas.length > 6 && <p className="rodape-nota">Mais {alertas.length - 6} transações em alerta neste recorte</p>}
    </Cartao>
  );
}
