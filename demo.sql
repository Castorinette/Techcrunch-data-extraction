
-- Affichage du nombre d'elements de chaque table
SELECT
    (SELECT COUNT(*) FROM articles) AS articles_count,
    (SELECT COUNT(*) FROM pipelines_runs) AS runs_count,
    (SELECT COUNT(*) FROM dim_date) AS date_count;


-- Tags existants
SELECT UNNEST(tags) AS tag, COUNT(*) AS nb
FROM articles
GROUP BY tag
ORDER BY nb DESC