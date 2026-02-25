-- Camada Gold (Views para consumo no Power BI)

CREATE VIEW vw_transacoes_enriquecidas AS
SELECT
  ft.id_transacao,
  ft.data,
  dd.ano, dd.mes, dd.trimestre, dd.nome_mes, dd.nome_dia_semana, dd.is_fim_de_semana,
  ft.tipo_transacao,
  ft.valor,
  dc.id_conta,
  dc.tipo_conta,
  dc.saldo AS saldo_atual,
  cli.id_cliente,
  cli.nome AS nome_cliente,
  cli.cidade,
  cli.idade,
  cli.renda_mensal
FROM fato_transacoes ft
JOIN dim_data dd ON dd.data = ft.data
JOIN dim_contas dc ON dc.id_conta = ft.id_conta
JOIN dim_clientes cli ON cli.id_cliente = dc.id_cliente;

CREATE VIEW vw_kpi_mensal AS
SELECT
  dd.ano,
  dd.mes,
  printf('%04d-%02d', dd.ano, dd.mes) AS ano_mes,
  COUNT(*) AS qtd_transacoes,
  ROUND(SUM(ft.valor), 2) AS total_transacionado,
  ROUND(AVG(ft.valor), 2) AS ticket_medio,
  ROUND(SUM(CASE WHEN lower(ft.tipo_transacao) LIKE '%cr%' THEN ft.valor ELSE 0 END), 2) AS total_credito,
  ROUND(SUM(CASE WHEN lower(ft.tipo_transacao) LIKE '%deb%' THEN ft.valor ELSE 0 END), 2) AS total_debito
FROM fato_transacoes ft
JOIN dim_data dd ON dd.data = ft.data
GROUP BY dd.ano, dd.mes;


CREATE VIEW vw_alertas_transacao AS
SELECT
  v.*,
  CASE WHEN v.valor >= 4000 THEN 1 ELSE 0 END AS flag_valor_alto
FROM vw_transacoes_enriquecidas v;

-- ==========================
-- GOLD EXTRA (Bancão)
-- ==========================

-- 1) Clientes ativos por janela (30/60/90) baseado na última data do dataset
CREATE VIEW IF NOT EXISTS vw_clientes_ativos AS
WITH max_data AS (
  SELECT MAX(data) AS max_data FROM fato_transacoes
),
last_tx AS (
  SELECT
    dc.id_cliente,
    MAX(ft.data) AS ultima_data
  FROM fato_transacoes ft
  JOIN dim_contas dc ON dc.id_conta = ft.id_conta
  GROUP BY dc.id_cliente
)
SELECT
  l.id_cliente,
  l.ultima_data,
  CASE WHEN julianday((SELECT max_data FROM max_data)) - julianday(l.ultima_data) <= 30 THEN 1 ELSE 0 END AS ativo_30d,
  CASE WHEN julianday((SELECT max_data FROM max_data)) - julianday(l.ultima_data) <= 60 THEN 1 ELSE 0 END AS ativo_60d,
  CASE WHEN julianday((SELECT max_data FROM max_data)) - julianday(l.ultima_data) <= 90 THEN 1 ELSE 0 END AS ativo_90d
FROM last_tx l;

-- 2) Ranking de clientes (volume e frequência)
CREATE VIEW IF NOT EXISTS vw_ranking_clientes AS
SELECT
  v.id_cliente,
  v.nome_cliente,
  v.cidade,
  COUNT(*) AS qtd_transacoes,
 ROUND(SUM(v.valor),2) AS total_transacionado,
ROUND(AVG(v.valor),2) AS ticket_medio
FROM vw_transacoes_enriquecidas v
GROUP BY v.id_cliente, v.nome_cliente, v.cidade;


-- 3) Mix por mês (crédito x débito)
CREATE VIEW IF NOT EXISTS vw_mix_mensal AS
SELECT
  printf('%04d-%02d', ano, mes) AS ano_mes,
  ROUND(SUM(CASE WHEN lower(tipo_transacao) LIKE '%cr%' THEN valor ELSE 0 END), 2) AS total_credito,
  ROUND(SUM(CASE WHEN lower(tipo_transacao) LIKE '%deb%' THEN valor ELSE 0 END), 2) AS total_debito,
  COUNT(*) AS qtd_transacoes
FROM vw_transacoes_enriquecidas
GROUP BY printf('%04d-%02d', ano, mes);


-- 4) Alertas por renda (valor alto relativo à renda do cliente)
CREATE VIEW IF NOT EXISTS vw_alertas_por_renda AS
SELECT
  v.*,
  CASE
    WHEN v.renda_mensal > 0 AND v.valor >= (v.renda_mensal * 1.0) THEN 1
    ELSE 0
  END AS flag_valor_maior_que_renda
FROM vw_transacoes_enriquecidas v;

-- 5) Top contas por saldo (carteira)
CREATE VIEW IF NOT EXISTS vw_top_contas_saldo AS
SELECT
  dc.id_conta,
  dc.tipo_conta,
  dc.saldo,
  cli.id_cliente,
  cli.nome,
  cli.cidade,
  cli.renda_mensal
FROM dim_contas dc
JOIN dim_clientes cli ON cli.id_cliente = dc.id_cliente
ORDER BY dc.saldo DESC;

DROP VIEW IF EXISTS vw_primeira_transacao_cliente;

CREATE VIEW vw_primeira_transacao_cliente AS
WITH first_tx AS (
  SELECT
    id_cliente,
    MIN(data) AS primeira_data
  FROM vw_transacoes_enriquecidas
  GROUP BY id_cliente
)
SELECT
  id_cliente,
  primeira_data,
  substr(primeira_data, 1, 7) AS cohort_ano_mes
FROM first_tx;
