PRAGMA foreign_keys = ON;

-- STAGING
CREATE TABLE stg_clientes (
  id_cliente INTEGER PRIMARY KEY,
  nome TEXT,
  idade INTEGER,
  cidade TEXT,
  renda_mensal REAL
);

CREATE TABLE stg_contas (
  id_conta INTEGER PRIMARY KEY,
  id_cliente INTEGER NOT NULL,
  tipo_conta TEXT,
  saldo REAL,
  FOREIGN KEY (id_cliente) REFERENCES stg_clientes(id_cliente)
);

CREATE TABLE stg_transacoes (
  id_transacao INTEGER PRIMARY KEY,
  id_conta INTEGER NOT NULL,
  data TEXT NOT NULL,
  tipo_transacao TEXT NOT NULL,
  valor REAL NOT NULL,
  FOREIGN KEY (id_conta) REFERENCES stg_contas(id_conta)
);

-- CORE
CREATE TABLE dim_clientes (
  id_cliente INTEGER PRIMARY KEY,
  nome TEXT,
  idade INTEGER CHECK (idade >= 0),
  cidade TEXT,
  renda_mensal REAL CHECK (renda_mensal >= 0)
);

CREATE TABLE dim_contas (
  id_conta INTEGER PRIMARY KEY,
  id_cliente INTEGER NOT NULL,
  tipo_conta TEXT,
  saldo REAL,
  FOREIGN KEY (id_cliente) REFERENCES dim_clientes(id_cliente)
);

CREATE TABLE dim_data (
  data TEXT PRIMARY KEY,
  ano INTEGER,
  mes INTEGER,
  dia INTEGER,
  trimestre INTEGER,
  nome_mes TEXT,
  dia_semana INTEGER,
  nome_dia_semana TEXT,
  is_fim_de_semana INTEGER CHECK (is_fim_de_semana IN (0,1))
);

CREATE TABLE fato_transacoes (
  id_transacao INTEGER PRIMARY KEY,
  id_conta INTEGER NOT NULL,
  data TEXT NOT NULL,
  tipo_transacao TEXT NOT NULL,
  valor REAL NOT NULL CHECK (valor >= 0),
  FOREIGN KEY (id_conta) REFERENCES dim_contas(id_conta),
  FOREIGN KEY (data) REFERENCES dim_data(data)
);

-- Indexes
CREATE INDEX idx_fato_transacoes_data ON fato_transacoes(data);
CREATE INDEX idx_fato_transacoes_conta ON fato_transacoes(id_conta);
CREATE INDEX idx_dim_contas_cliente ON dim_contas(id_cliente);
