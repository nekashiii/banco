PRAGMA foreign_keys = ON;

CREATE TABLE cfg_parametros (
  chave     TEXT PRIMARY KEY,
  valor     REAL NOT NULL,
  descricao TEXT
);

CREATE TABLE meta_execucoes (
  run_id         TEXT PRIMARY KEY,
  iniciado_em    TEXT NOT NULL,
  finalizado_em  TEXT,
  status         TEXT NOT NULL,
  versao_codigo  TEXT,
  contagens_json TEXT
);

CREATE TABLE meta_qualidade (
  run_id     TEXT NOT NULL,
  teste      TEXT NOT NULL,
  severidade TEXT NOT NULL CHECK (severidade IN ('error', 'warn')),
  violacoes  INTEGER NOT NULL,
  status     TEXT NOT NULL CHECK (status IN ('PASS', 'WARN', 'FAIL')),
  descricao  TEXT,
  PRIMARY KEY (run_id, teste)
);

CREATE TABLE rej_registros (
  entidade      TEXT NOT NULL,
  arquivo       TEXT NOT NULL,
  linha_arquivo INTEGER NOT NULL,
  id_origem     TEXT,
  motivo        TEXT NOT NULL
);

CREATE TABLE stg_clientes (
  id_cliente TEXT, nome TEXT, idade TEXT, cidade TEXT, renda TEXT,
  _arquivo TEXT NOT NULL, _linha INTEGER NOT NULL
);

CREATE TABLE stg_contas (
  id_conta TEXT, id_cliente TEXT, tipo TEXT, saldo TEXT,
  _arquivo TEXT NOT NULL, _linha INTEGER NOT NULL
);

CREATE TABLE stg_transacoes (
  id_transacao TEXT, id_conta TEXT, data TEXT, valor TEXT, tipo TEXT,
  _arquivo TEXT NOT NULL, _linha INTEGER NOT NULL
);

CREATE TABLE dim_clientes (
  id_cliente   INTEGER PRIMARY KEY,
  nome         TEXT,
  idade        INTEGER NOT NULL CHECK (idade BETWEEN 0 AND 120),
  cidade       TEXT NOT NULL,
  renda_mensal REAL NOT NULL CHECK (renda_mensal >= 0)
);

CREATE TABLE dim_contas (
  id_conta   INTEGER PRIMARY KEY,
  id_cliente INTEGER NOT NULL REFERENCES dim_clientes (id_cliente),
  tipo_conta TEXT NOT NULL CHECK (tipo_conta IN ('corrente', 'poupanca')),
  saldo      REAL NOT NULL
);

-- anos completos: exigência do Power BI para marcar como tabela de datas
CREATE TABLE dim_data (
  data             TEXT PRIMARY KEY,
  ano              INTEGER NOT NULL,
  mes              INTEGER NOT NULL,
  dia              INTEGER NOT NULL,
  trimestre        INTEGER NOT NULL,
  ano_mes          TEXT NOT NULL,
  nome_mes         TEXT NOT NULL,
  dia_semana       INTEGER NOT NULL,
  nome_dia_semana  TEXT NOT NULL,
  is_fim_de_semana INTEGER NOT NULL CHECK (is_fim_de_semana IN (0, 1))
);

CREATE TABLE fato_transacoes (
  id_transacao   INTEGER PRIMARY KEY,
  id_conta       INTEGER NOT NULL REFERENCES dim_contas (id_conta),
  data           TEXT NOT NULL REFERENCES dim_data (data),
  tipo_transacao TEXT NOT NULL CHECK (tipo_transacao IN ('credito', 'debito')),
  valor          REAL NOT NULL CHECK (valor > 0)
);

CREATE INDEX idx_fato_transacoes_data  ON fato_transacoes (data);
CREATE INDEX idx_fato_transacoes_conta ON fato_transacoes (id_conta);
CREATE INDEX idx_dim_contas_cliente    ON dim_contas (id_cliente);
