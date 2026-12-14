export type Tipo = "credito" | "debito";
export type StatusTeste = "PASS" | "WARN" | "FAIL";

export interface Transacao {
  id_transacao: number;
  data: string;
  ano: number;
  ano_mes: string;
  tipo: Tipo;
  valor: number;
  id_conta: number;
  tipo_conta: "corrente" | "poupanca";
  id_cliente: number;
  cidade: string;
  flag_valor_alto: 0 | 1;
  flag_valor_maior_que_renda: 0 | 1;
}

export interface Cliente {
  id_cliente: number;
  nome: string;
  cidade: string;
  idade: number;
  renda_mensal: number;
  ultima_data: string | null;
  dias_sem_transacao: number | null;
  ativo_30d: 0 | 1;
  ativo_90d: 0 | 1;
}

export interface ResultadoQualidade {
  teste: string;
  severidade: "error" | "warn";
  status: StatusTeste;
  violacoes: number;
  descricao: string | null;
}

export interface TransacoesColunares {
  dia_zero: string;
  colunas: string[];
  linhas: number[][];
}

export interface SnapshotBruto extends Omit<Snapshot, "transacoes"> {
  transacoes: TransacoesColunares;
}

export interface Snapshot {
  versao_schema: number;
  execucao: {
    run_id: string;
    iniciado_em: string;
    finalizado_em: string | null;
    status: string;
    versao_codigo: string | null;
  };
  linhagem: { staging: Record<string, number>; core: Record<string, number> };
  qualidade: ResultadoQualidade[];
  rejeicoes: { entidade: string; motivo: string; qtd: number }[];
  parametros: Record<string, number>;
  clientes: Cliente[];
  transacoes: Transacao[];
}

export interface Filtros {
  ano: string;
  anoMes: string;
  cidade: string;
  conta: string;
  tipo: string;
}

export const SEM_FILTRO: Filtros = { ano: "", anoMes: "", cidade: "", conta: "", tipo: "" };
