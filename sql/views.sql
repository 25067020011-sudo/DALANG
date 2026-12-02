-- Data latih/uji tahap 1 (3 kelas): semua tweet berlabel pasti, split mengikuti akun
CREATE VIEW v_stage1 AS
SELECT t.tweet_id, t.text_clean, t.length_bin, a.split,
       a.label_stage1 AS label
FROM tweets t
JOIN accounts a ON a.account_id = t.account_id
WHERE a.label_stage1 IN ('human', 'classic_bot', 'llm')
  AND a.split IN ('train', 'val', 'test')
  AND t.origin IN ('real', 'synthetic');

-- Data latih/uji tahap 2 (atribusi): label diambil dari model yang membangkitkan
CREATE VIEW v_stage2 AS
SELECT t.tweet_id, t.text_clean, t.length_bin, a.split,
       m.model_class AS label, m.model_version, g.prompt_id
FROM tweets t
JOIN accounts a    ON a.account_id = t.account_id
JOIN generations g ON g.tweet_id   = t.tweet_id
JOIN llm_models m  ON m.model_id   = g.model_id
WHERE m.in_training = TRUE
  AND a.split IN ('train', 'val', 'test');

-- Set open-set D7: model yang tidak pernah dilihat saat latih
CREATE VIEW v_openset AS
SELECT t.tweet_id, t.text_clean, t.length_bin, m.model_name
FROM tweets t
JOIN generations g ON g.tweet_id = t.tweet_id
JOIN llm_models m  ON m.model_id = g.model_id
WHERE m.in_training = FALSE;

-- Set ketahanan D6 dengan label asal dari tweet sumber
CREATE VIEW v_robust AS
SELECT d.tweet_id, d.text_clean, d.length_bin,
       p.perturbation_type, p.paraphraser_model_id,
       m.model_class AS label
FROM perturbations p
JOIN tweets d      ON d.tweet_id = p.derived_tweet_id
JOIN generations g ON g.tweet_id = p.source_tweet_id
JOIN llm_models m  ON m.model_id = g.model_id;

-- Pasangan label dua anotator untuk menghitung Cohen's kappa
CREATE VIEW v_kappa_pairs AS
SELECT a1.tweet_id,
       a1.label_stage1 AS label_a1,
       a2.label_stage1 AS label_a2
FROM annotations a1
JOIN annotators n1 ON n1.annotator_id = a1.annotator_id AND n1.code = 'A1'
JOIN annotations a2 ON a2.tweet_id = a1.tweet_id AND a2.is_adjudicated = FALSE
JOIN annotators n2 ON n2.annotator_id = a2.annotator_id AND n2.code = 'A2'
WHERE a1.is_adjudicated = FALSE;
