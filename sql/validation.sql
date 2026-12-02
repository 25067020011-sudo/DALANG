-- 1. Tweet sintetis tanpa jejak generations
SELECT t.tweet_id FROM tweets t
LEFT JOIN generations g ON g.tweet_id = t.tweet_id
WHERE t.origin = 'synthetic' AND g.tweet_id IS NULL;

-- 2. Tweet turunan tanpa baris perturbations
SELECT t.tweet_id FROM tweets t
LEFT JOIN perturbations p ON p.derived_tweet_id = t.tweet_id
WHERE t.origin = 'perturbed' AND p.derived_tweet_id IS NULL;

-- 3. Model open-set yang bocor ke data latih
SELECT t.tweet_id FROM tweets t
JOIN accounts a    ON a.account_id = t.account_id
JOIN generations g ON g.tweet_id   = t.tweet_id
JOIN llm_models m  ON m.model_id   = g.model_id
WHERE m.in_training = FALSE AND a.split IN ('train', 'val');

-- 4. length_bin tidak cocok dengan n_words
SELECT tweet_id FROM tweets
WHERE (n_words BETWEEN 1  AND 10 AND length_bin <> '1-10')
   OR (n_words BETWEEN 11 AND 20 AND length_bin <> '11-20')
   OR (n_words BETWEEN 21 AND 40 AND length_bin <> '21-40')
   OR (n_words > 40              AND length_bin <> '>40');

-- 5. Prompt yang tidak dikirim ke semua model inti (matriks tidak seimbang)
SELECT p.prompt_id, COUNT(DISTINCT m.model_class) AS n_core
FROM prompts p
JOIN generations g ON g.prompt_id = p.prompt_id
JOIN llm_models m  ON m.model_id  = g.model_id AND m.is_core = TRUE
GROUP BY p.prompt_id
HAVING COUNT(DISTINCT m.model_class) < 5;

-- 6. Teks yang mungkin masih memuat username asli
SELECT tweet_id FROM tweets
WHERE origin = 'real' AND text_clean LIKE '%@%';
