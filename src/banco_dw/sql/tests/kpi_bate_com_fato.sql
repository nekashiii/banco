-- severity: error
-- descricao: A soma de vw_kpi_mensal bate com a soma de fato_transacoes (gold não perde nem duplica linha)
SELECT k.qtd, f.qtd AS qtd_fato, k.total, f.total AS total_fato
FROM (SELECT SUM(qtd_transacoes) AS qtd, SUM(total_transacionado) AS total FROM vw_kpi_mensal) k,
     (SELECT COUNT(*) AS qtd, SUM(valor) AS total FROM fato_transacoes) f
WHERE k.qtd <> f.qtd OR ABS(k.total - f.total) > 0.01 * (SELECT COUNT(*) FROM vw_kpi_mensal);
