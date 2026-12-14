-- severity: error
-- descricao: Os dois tipos de transação existem no fato (um tipo inteiro sumindo indica erro de normalização)
SELECT tipo FROM (SELECT 'credito' AS tipo UNION ALL SELECT 'debito') t
WHERE NOT EXISTS (SELECT 1 FROM fato_transacoes f WHERE f.tipo_transacao = t.tipo);
