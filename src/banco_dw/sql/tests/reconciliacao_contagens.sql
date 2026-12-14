-- severity: error
-- descricao: Toda linha do staging termina no core ou na quarentena (nada some no caminho)
WITH c AS (
  SELECT 'clientes' AS entidade,
         (SELECT COUNT(*) FROM stg_clientes) AS stg,
         (SELECT COUNT(*) FROM dim_clientes) AS core
  UNION ALL
  SELECT 'contas', (SELECT COUNT(*) FROM stg_contas), (SELECT COUNT(*) FROM dim_contas)
  UNION ALL
  SELECT 'transacoes', (SELECT COUNT(*) FROM stg_transacoes), (SELECT COUNT(*) FROM fato_transacoes)
)
SELECT c.entidade, c.stg, c.core,
       (SELECT COUNT(*) FROM rej_registros r WHERE r.entidade = c.entidade) AS rejeitadas
FROM c
WHERE c.stg <> c.core + (SELECT COUNT(*) FROM rej_registros r WHERE r.entidade = c.entidade);
