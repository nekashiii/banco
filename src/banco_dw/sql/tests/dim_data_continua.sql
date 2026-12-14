-- severity: error
-- descricao: dim_data não tem buracos e cobre anos completos
SELECT MIN(data) AS ini, MAX(data) AS fim, COUNT(*) AS dias
FROM dim_data
HAVING COUNT(*) <> CAST(julianday(MAX(data)) - julianday(MIN(data)) AS INTEGER) + 1
    OR substr(MIN(data), 6) <> '01-01'
    OR substr(MAX(data), 6) <> '12-31';
