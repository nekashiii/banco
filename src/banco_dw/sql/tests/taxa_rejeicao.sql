-- severity: error
-- descricao: Taxa de rejeição por entidade não ultrapassa cfg_parametros.taxa_max_rejeicao
WITH stg AS (
  SELECT 'clientes' AS entidade, COUNT(*) AS n FROM stg_clientes
  UNION ALL SELECT 'contas', COUNT(*) FROM stg_contas
  UNION ALL SELECT 'transacoes', COUNT(*) FROM stg_transacoes
),
rej AS (
  SELECT entidade, COUNT(*) AS n FROM rej_registros GROUP BY entidade
)
SELECT stg.entidade, stg.n AS linhas, rej.n AS rejeitadas,
       ROUND(1.0 * rej.n / stg.n, 4) AS taxa
FROM stg
JOIN rej ON rej.entidade = stg.entidade
WHERE 1.0 * rej.n / stg.n > (SELECT valor FROM cfg_parametros WHERE chave = 'taxa_max_rejeicao');
