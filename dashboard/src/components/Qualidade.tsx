import { AlertTriangle, CheckCircle2, Database, XCircle } from "lucide-react";
import { numero } from "../format";
import type { Snapshot } from "../types";
import { Cartao } from "./Cartao";

const NOMES: Record<string, string> = {
  reconciliacao_contagens: "Toda linha bruta aceita ou rejeitada com motivo",
  taxa_rejeicao: "Taxa de rejeição dentro do limite",
  staging_nao_vazio: "Arquivos de entrada não vazios",
  kpi_credito_mais_debito: "Crédito + débito = total do mês",
  kpi_bate_com_fato: "KPI mensal bate com a tabela fato",
  dim_data_continua: "Calendário contínuo",
  dominio_tipo_transacao: "Apenas crédito e débito",
  clientes_sem_conta: "Clientes sem conta",
  contas_sem_transacao: "Contas sem transação",
};

export function Qualidade({ snapshot }: { snapshot: Snapshot }) {
  const { linhagem, qualidade } = snapshot;
  const etapas = [
    { nome: "Linhas brutas", valor: Object.values(linhagem.staging).reduce((a, b) => a + b, 0) },
    { nome: "Transações válidas", valor: linhagem.core.fato_transacoes ?? 0 },
    { nome: "Clientes", valor: linhagem.core.dim_clientes ?? 0 },
    { nome: "Rejeitadas", valor: linhagem.core.rej_registros ?? 0 },
  ];
  const aprovados = qualidade.filter((q) => q.status === "PASS").length;

  return (
    <Cartao titulo="Qualidade dos dados"
      resumo="O banco só é publicado se todos os testes bloqueantes passarem"
      extra={<span className="badge badge-sucesso">{aprovados}/{qualidade.length} aprovados</span>}>
      <div className="linhagem">
        {etapas.map((e) => (
          <div key={e.nome}>
            <Database size={14} />
            <strong>{numero(e.valor)}</strong>
            <span>{e.nome}</span>
          </div>
        ))}
      </div>
      <ul className="testes">
        {qualidade.map((q) => (
          <li key={q.teste} className={`teste-${q.status.toLowerCase()}`}>
            {q.status === "PASS" ? <CheckCircle2 size={16} /> : q.status === "WARN" ? <AlertTriangle size={16} /> : <XCircle size={16} />}
            <span>{NOMES[q.teste] ?? q.descricao ?? q.teste}</span>
            {q.violacoes > 0 && <span className="badge badge-contorno">{q.violacoes}</span>}
          </li>
        ))}
      </ul>
    </Cartao>
  );
}
