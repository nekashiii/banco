-- severity: error
-- descricao: Nenhum arquivo de entrada chegou vazio
SELECT entidade FROM (
  SELECT 'clientes' AS entidade, COUNT(*) AS n FROM stg_clientes
  UNION ALL SELECT 'contas', COUNT(*) FROM stg_contas
  UNION ALL SELECT 'transacoes', COUNT(*) FROM stg_transacoes
) WHERE n = 0;
