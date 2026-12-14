-- Duplicatas: vence a primeira ocorrência no arquivo; as demais vão para rej_registros.
-- A ordem importa: contas validam FK contra dim_clientes já carregada, transações contra dim_contas.

CREATE TEMP TABLE _clientes AS
SELECT
  _arquivo, _linha,
  id_cliente           AS id_origem,
  to_int(id_cliente)   AS id_cliente,
  clean_txt(nome)      AS nome,
  to_int(idade)        AS idade,
  clean_txt(cidade)    AS cidade,
  to_num(renda)        AS renda_mensal
FROM stg_clientes;

CREATE TEMP TABLE _clientes_av AS
SELECT
  c.*,
  CASE
    WHEN c.id_cliente IS NULL THEN 'id_cliente ausente ou inválido'
    WHEN ROW_NUMBER() OVER (PARTITION BY c.id_cliente ORDER BY c._linha) > 1 THEN 'id_cliente duplicado'
    WHEN c.idade IS NULL OR c.idade NOT BETWEEN 0 AND 120 THEN 'idade ausente ou fora de 0-120'
    WHEN c.renda_mensal IS NULL OR c.renda_mensal < 0 THEN 'renda ausente, inválida ou negativa'
    WHEN c.cidade IS NULL THEN 'cidade vazia'
  END AS motivo
FROM _clientes c;

INSERT INTO dim_clientes (id_cliente, nome, idade, cidade, renda_mensal)
SELECT id_cliente, nome, idade, cidade, renda_mensal
FROM _clientes_av WHERE motivo IS NULL;

INSERT INTO rej_registros (entidade, arquivo, linha_arquivo, id_origem, motivo)
SELECT 'clientes', _arquivo, _linha, id_origem, motivo
FROM _clientes_av WHERE motivo IS NOT NULL;

CREATE TEMP TABLE _contas AS
SELECT
  _arquivo, _linha,
  id_conta            AS id_origem,
  to_int(id_conta)    AS id_conta,
  to_int(id_cliente)  AS id_cliente,
  CASE norm(tipo)
    WHEN 'corrente'          THEN 'corrente'
    WHEN 'conta corrente'    THEN 'corrente'
    WHEN 'cc'                THEN 'corrente'
    WHEN 'poupanca'          THEN 'poupanca'
    WHEN 'conta poupanca'    THEN 'poupanca'
    WHEN 'cp'                THEN 'poupanca'
  END                 AS tipo_conta,
  to_num(saldo)       AS saldo
FROM stg_contas;

CREATE TEMP TABLE _contas_av AS
SELECT
  c.*,
  CASE
    WHEN c.id_conta IS NULL THEN 'id_conta ausente ou inválido'
    WHEN ROW_NUMBER() OVER (PARTITION BY c.id_conta ORDER BY c._linha) > 1 THEN 'id_conta duplicado'
    WHEN c.id_cliente IS NULL THEN 'id_cliente ausente ou inválido'
    WHEN NOT EXISTS (SELECT 1 FROM dim_clientes d WHERE d.id_cliente = c.id_cliente) THEN 'cliente inexistente ou rejeitado'
    WHEN c.tipo_conta IS NULL THEN 'tipo_conta desconhecido'
    WHEN c.saldo IS NULL THEN 'saldo ausente ou inválido'
  END AS motivo
FROM _contas c;

INSERT INTO dim_contas (id_conta, id_cliente, tipo_conta, saldo)
SELECT id_conta, id_cliente, tipo_conta, saldo
FROM _contas_av WHERE motivo IS NULL;

INSERT INTO rej_registros (entidade, arquivo, linha_arquivo, id_origem, motivo)
SELECT 'contas', _arquivo, _linha, id_origem, motivo
FROM _contas_av WHERE motivo IS NOT NULL;

CREATE TEMP TABLE _transacoes AS
SELECT
  _arquivo, _linha,
  id_transacao          AS id_origem,
  to_int(id_transacao)  AS id_transacao,
  to_int(id_conta)      AS id_conta,
  to_date(data)         AS data,
  CASE norm(tipo)
    WHEN 'credito' THEN 'credito'
    WHEN 'c'       THEN 'credito'
    WHEN 'cr'      THEN 'credito'
    WHEN 'debito'  THEN 'debito'
    WHEN 'd'       THEN 'debito'
    WHEN 'db'      THEN 'debito'
  END                   AS tipo_transacao,
  to_num(valor)         AS valor
FROM stg_transacoes;

CREATE TEMP TABLE _transacoes_av AS
SELECT
  t.*,
  CASE
    WHEN t.id_transacao IS NULL THEN 'id_transacao ausente ou inválido'
    WHEN ROW_NUMBER() OVER (PARTITION BY t.id_transacao ORDER BY t._linha) > 1 THEN 'id_transacao duplicado'
    WHEN t.id_conta IS NULL THEN 'id_conta ausente ou inválido'
    WHEN NOT EXISTS (SELECT 1 FROM dim_contas d WHERE d.id_conta = t.id_conta) THEN 'conta inexistente ou rejeitada'
    WHEN t.data IS NULL THEN 'data ausente ou inválida'
    WHEN t.tipo_transacao IS NULL THEN 'tipo_transacao desconhecido'
    WHEN t.valor IS NULL OR t.valor <= 0 THEN 'valor ausente, inválido ou <= 0'
  END AS motivo
FROM _transacoes t;

INSERT INTO dim_data (
  data, ano, mes, dia, trimestre, ano_mes, nome_mes, dia_semana, nome_dia_semana, is_fim_de_semana
)
WITH RECURSIVE
limites AS (
  SELECT date(MIN(data), 'start of year')                      AS ini,
         date(MAX(data), 'start of year', '+1 year', '-1 day') AS fim
  FROM _transacoes_av WHERE motivo IS NULL
),
cal(d) AS (
  SELECT ini FROM limites WHERE ini IS NOT NULL
  UNION ALL
  SELECT date(d, '+1 day') FROM cal, limites WHERE d < limites.fim
)
SELECT
  d,
  CAST(strftime('%Y', d) AS INTEGER),
  CAST(strftime('%m', d) AS INTEGER),
  CAST(strftime('%d', d) AS INTEGER),
  (CAST(strftime('%m', d) AS INTEGER) - 1) / 3 + 1,
  strftime('%Y-%m', d),
  CASE strftime('%m', d)
    WHEN '01' THEN 'Jan' WHEN '02' THEN 'Fev' WHEN '03' THEN 'Mar'
    WHEN '04' THEN 'Abr' WHEN '05' THEN 'Mai' WHEN '06' THEN 'Jun'
    WHEN '07' THEN 'Jul' WHEN '08' THEN 'Ago' WHEN '09' THEN 'Set'
    WHEN '10' THEN 'Out' WHEN '11' THEN 'Nov' WHEN '12' THEN 'Dez'
  END,
  CAST(strftime('%w', d) AS INTEGER),
  CASE strftime('%w', d)
    WHEN '0' THEN 'Dom' WHEN '1' THEN 'Seg' WHEN '2' THEN 'Ter'
    WHEN '3' THEN 'Qua' WHEN '4' THEN 'Qui' WHEN '5' THEN 'Sex'
    WHEN '6' THEN 'Sáb'
  END,
  CASE WHEN strftime('%w', d) IN ('0', '6') THEN 1 ELSE 0 END
FROM cal;

INSERT INTO fato_transacoes (id_transacao, id_conta, data, tipo_transacao, valor)
SELECT id_transacao, id_conta, data, tipo_transacao, valor
FROM _transacoes_av WHERE motivo IS NULL;

INSERT INTO rej_registros (entidade, arquivo, linha_arquivo, id_origem, motivo)
SELECT 'transacoes', _arquivo, _linha, id_origem, motivo
FROM _transacoes_av WHERE motivo IS NOT NULL;
