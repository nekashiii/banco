-- severity: error
-- descricao: Em vw_kpi_mensal, total_transacionado = total_credito + total_debito (pegaria o bug do 'débito' zerado)
SELECT ano_mes, total_transacionado, total_credito, total_debito
FROM vw_kpi_mensal
WHERE ABS(total_transacionado - (total_credito + total_debito)) > 0.011;
