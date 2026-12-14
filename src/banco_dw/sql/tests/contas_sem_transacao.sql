-- severity: warn
-- descricao: Contas sem nenhuma transação no período
SELECT d.id_conta, d.id_cliente
FROM dim_contas d
WHERE NOT EXISTS (SELECT 1 FROM fato_transacoes f WHERE f.id_conta = d.id_conta);
