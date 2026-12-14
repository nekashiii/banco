-- severity: warn
-- descricao: Clientes cadastrados sem nenhuma conta
SELECT c.id_cliente, c.nome
FROM dim_clientes c
WHERE NOT EXISTS (SELECT 1 FROM dim_contas d WHERE d.id_cliente = c.id_cliente);
