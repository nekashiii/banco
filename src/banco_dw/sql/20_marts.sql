CREATE VIEW vw_transacoes_enriquecidas AS
SELECT
  ft.id_transacao,
  ft.data,
  dd.ano, dd.mes, dd.trimestre, dd.ano_mes, dd.nome_mes, dd.nome_dia_semana, dd.is_fim_de_semana,
  ft.tipo_transacao,
  ft.valor,
  CASE ft.tipo_transacao WHEN 'credito' THEN ft.valor ELSE -ft.valor END AS valor_com_sinal,
  dc.id_conta,
  dc.tipo_conta,
  dc.saldo AS saldo_atual,
  cli.id_cliente,
  cli.nome AS nome_cliente,
  cli.cidade,
  cli.idade,
  cli.renda_mensal
FROM fato_transacoes ft
JOIN dim_data     dd  ON dd.data = ft.data
JOIN dim_contas   dc  ON dc.id_conta = ft.id_conta
JOIN dim_clientes cli ON cli.id_cliente = dc.id_cliente;


CREATE VIEW vw_kpi_mensal AS
SELECT
  ano,
  mes,
  ano_mes,
  COUNT(*)                                                                      AS qtd_transacoes,
  COUNT(DISTINCT id_cliente)                                                    AS qtd_clientes_transacionando,
  ROUND(SUM(valor), 2)                                                          AS total_transacionado,
  ROUND(AVG(valor), 2)                                                          AS ticket_medio,
  ROUND(SUM(CASE WHEN tipo_transacao = 'credito' THEN valor ELSE 0 END), 2)     AS total_credito,
  ROUND(SUM(CASE WHEN tipo_transacao = 'debito'  THEN valor ELSE 0 END), 2)     AS total_debito,
  ROUND(SUM(valor_com_sinal), 2)                                                AS fluxo_liquido
FROM vw_transacoes_enriquecidas
GROUP BY ano, mes, ano_mes;


-- só saídas: crédito de salário >= renda é o esperado, não um risco
CREATE VIEW vw_alertas_transacao AS
WITH p AS (
  SELECT
    (SELECT valor FROM cfg_parametros WHERE chave = 'limite_valor_alto')     AS limite_valor_alto,
    (SELECT valor FROM cfg_parametros WHERE chave = 'multiplo_renda_alerta') AS multiplo_renda
),
flags AS (
  SELECT
    v.*,
    CASE WHEN v.tipo_transacao = 'debito' AND v.valor >= p.limite_valor_alto THEN 1 ELSE 0 END AS flag_valor_alto,
    CASE WHEN v.tipo_transacao = 'debito' AND v.renda_mensal > 0 AND v.valor >= v.renda_mensal * p.multiplo_renda
      THEN 1 ELSE 0 END AS flag_valor_maior_que_renda
  FROM vw_transacoes_enriquecidas v CROSS JOIN p
)
SELECT *, flag_valor_alto + flag_valor_maior_que_renda AS qtd_flags
FROM flags;


-- referência é a última data do dataset, não hoje, para o resultado ser reprodutível
CREATE VIEW vw_clientes_ativos AS
WITH ref AS (
  SELECT MAX(data) AS data_referencia FROM fato_transacoes
),
ultima AS (
  SELECT dc.id_cliente, MAX(ft.data) AS ultima_data
  FROM fato_transacoes ft
  JOIN dim_contas dc ON dc.id_conta = ft.id_conta
  GROUP BY dc.id_cliente
),
base AS (
  SELECT
    cli.id_cliente,
    ref.data_referencia,
    u.ultima_data,
    CAST(julianday(ref.data_referencia) - julianday(u.ultima_data) AS INTEGER) AS dias_sem_transacao
  FROM dim_clientes cli
  CROSS JOIN ref
  LEFT JOIN ultima u ON u.id_cliente = cli.id_cliente
)
SELECT
  id_cliente,
  data_referencia,
  ultima_data,
  dias_sem_transacao,
  CASE WHEN dias_sem_transacao <= 30 THEN 1 ELSE 0 END AS ativo_30d,
  CASE WHEN dias_sem_transacao <= 60 THEN 1 ELSE 0 END AS ativo_60d,
  CASE WHEN dias_sem_transacao <= 90 THEN 1 ELSE 0 END AS ativo_90d
FROM base;


CREATE VIEW vw_ranking_clientes AS
WITH agg AS (
  SELECT
    id_cliente,
    nome_cliente,
    cidade,
    COUNT(*)             AS qtd_transacoes,
    ROUND(SUM(valor), 2) AS total_transacionado,
    ROUND(AVG(valor), 2) AS ticket_medio
  FROM vw_transacoes_enriquecidas
  GROUP BY id_cliente, nome_cliente, cidade
)
SELECT
  agg.*,
  RANK() OVER (ORDER BY total_transacionado DESC) AS rank_volume,
  RANK() OVER (ORDER BY qtd_transacoes DESC)      AS rank_frequencia
FROM agg;


CREATE VIEW vw_top_contas_saldo AS
SELECT
  dc.id_conta,
  dc.tipo_conta,
  dc.saldo,
  cli.id_cliente,
  cli.nome,
  cli.cidade,
  cli.renda_mensal,
  RANK() OVER (ORDER BY dc.saldo DESC) AS rank_saldo
FROM dim_contas dc
JOIN dim_clientes cli ON cli.id_cliente = dc.id_cliente;


CREATE VIEW vw_primeira_transacao_cliente AS
SELECT
  id_cliente,
  MIN(data)                AS primeira_data,
  substr(MIN(data), 1, 7)  AS cohort_ano_mes
FROM vw_transacoes_enriquecidas
GROUP BY id_cliente;
