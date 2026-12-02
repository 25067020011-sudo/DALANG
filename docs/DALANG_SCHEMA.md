# Schema Database — DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

Versi 1.0 · 2 Desember 2026 · Turunan langsung dari `DALANG_ERD.md`

---

## 1. Ringkasan

| Item | Keterangan |
|---|---|
| Target engine | **SQLite 3.35+** dan **DuckDB 0.10+**. DDL ditulis dengan SQL standar agar jalan di keduanya. |
| Jumlah tabel | 16 tabel + 5 view + query validasi |
| Tipe JSON | Disimpan sebagai `TEXT` berisi JSON valid (`hyperparams_json`, `probs_json`, `params_json`) |
| Boolean | `BOOLEAN` (SQLite menyimpannya sebagai 0/1) |
| Waktu | `TIMESTAMP` / `DATE` dalam format ISO 8601, zona UTC |
| Privasi | Tidak ada kolom username atau ID X mentah; `account_id` dan `tweet_id` data asli berupa hash SHA-256 + salt |

Urutan pembuatan tabel mengikuti dependensi foreign key: sumber → model & prompt → tweet → turunan → eksperimen → analisis.

---

## 2. DDL lengkap

Simpan blok di bawah sebagai `schema.sql`.

```sql
-- ============================================================
-- DALANG schema v1.0
-- SQLite: jalankan "PRAGMA foreign_keys = ON;" di setiap koneksi
-- ============================================================

-- ------------------------------------------------------------
-- A. DATA SUMBER
-- ------------------------------------------------------------

CREATE TABLE dataset_versions (
    dataset_version   TEXT PRIMARY KEY,                 -- contoh: 'v1.0-2026-12'
    codes             TEXT NOT NULL,                    -- 'D1,D2,D3,D4,D5,D6,D7'
    frozen_at         TIMESTAMP NOT NULL,
    content_hash      TEXT NOT NULL,                    -- SHA-256 seluruh isi
    hf_repo           TEXT,                             -- repo HuggingFace
    visibility        TEXT NOT NULL DEFAULT 'private'
                      CHECK (visibility IN ('public', 'private')),
    notes             TEXT
);

CREATE TABLE accounts (
    account_id        TEXT PRIMARY KEY,                 -- hash SHA-256 + salt, atau UUID untuk akun sintetis
    origin            TEXT NOT NULL
                      CHECK (origin IN ('real', 'synthetic')),
    source_dataset    TEXT NOT NULL
                      CHECK (source_dataset IN ('D1', 'D2', 'D3', 'D4')),
    created_at        TIMESTAMP,
    followers_count   INTEGER CHECK (followers_count >= 0),
    following_count   INTEGER CHECK (following_count >= 0),
    statuses_count    INTEGER CHECK (statuses_count >= 0),
    verified          BOOLEAN,
    profile_lang      TEXT,
    label_stage1      TEXT NOT NULL DEFAULT 'unknown'
                      CHECK (label_stage1 IN ('human', 'classic_bot', 'llm', 'unknown')),
    label_source      TEXT
                      CHECK (label_source IN ('generation', 'heuristic', 'annotation', 'pre2022')),
    split             TEXT NOT NULL
                      CHECK (split IN ('train', 'val', 'test', 'field'))
);

-- ------------------------------------------------------------
-- B. MODEL & PROMPT
-- ------------------------------------------------------------

CREATE TABLE llm_models (
    model_id          TEXT PRIMARY KEY,                 -- contoh: 'grok-<versi>'
    model_class       TEXT NOT NULL
                      CHECK (model_class IN ('claude', 'chatgpt', 'gemini', 'grok',
                                             'deepseek', 'open_weight', 'unknown')),
    provider          TEXT NOT NULL,                    -- Anthropic, OpenAI, Google, xAI, DeepSeek, Meta, Alibaba, ...
    model_name        TEXT NOT NULL,
    model_version     TEXT NOT NULL,                    -- persis seperti dikembalikan API
    access_type       TEXT NOT NULL
                      CHECK (access_type IN ('api', 'local')),
    is_core           BOOLEAN NOT NULL DEFAULT FALSE,   -- TRUE untuk 5 model inti
    in_training       BOOLEAN NOT NULL DEFAULT TRUE     -- FALSE untuk model open-set D7
);

CREATE TABLE prompts (
    prompt_id         TEXT PRIMARY KEY,
    topic             TEXT NOT NULL
                      CHECK (topic IN ('anggaran', 'keracunan', 'sppg', 'gizi', 'politik', 'ekonomi')),
    stance            TEXT NOT NULL
                      CHECK (stance IN ('pro', 'kontra', 'netral', 'sarkas')),
    persona           TEXT NOT NULL
                      CHECK (persona IN ('mahasiswa', 'ibu_rumah_tangga', 'pegawai', 'pengamat', 'anonim')),
    style             TEXT NOT NULL
                      CHECK (style IN ('baku', 'santai', 'campur_daerah')),
    length_target     TEXT NOT NULL
                      CHECK (length_target IN ('1_kalimat', '2_3_kalimat', 'utas')),
    template_text     TEXT NOT NULL,
    prompt_hash       TEXT NOT NULL UNIQUE,
    UNIQUE (topic, stance, persona, style, length_target)
);

-- ------------------------------------------------------------
-- C. TWEET (semua sumber dalam satu tabel)
-- ------------------------------------------------------------

CREATE TABLE tweets (
    tweet_id          TEXT PRIMARY KEY,                 -- hash untuk data asli, UUID untuk sintetis
    account_id        TEXT NOT NULL REFERENCES accounts(account_id),
    dataset_version   TEXT NOT NULL REFERENCES dataset_versions(dataset_version),
    dataset_code      TEXT NOT NULL
                      CHECK (dataset_code IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7')),
    origin            TEXT NOT NULL
                      CHECK (origin IN ('real', 'synthetic', 'perturbed')),
    text_clean        TEXT NOT NULL,                    -- URL -> [URL], mention -> [USER]
    posted_at         TIMESTAMP,
    lang              TEXT DEFAULT 'id',
    n_words           INTEGER NOT NULL CHECK (n_words > 0),
    length_bin        TEXT NOT NULL
                      CHECK (length_bin IN ('1-10', '11-20', '21-40', '>40')),
    tweet_type        TEXT DEFAULT 'original'
                      CHECK (tweet_type IN ('original', 'reply', 'quote', 'retweet')),
    reply_to_tweet_id TEXT,                             -- hash; tidak di-FK karena tweet induk bisa di luar korpus
    topic_mbg         TEXT
                      CHECK (topic_mbg IN ('anggaran', 'keracunan', 'sppg', 'gizi', 'politik', 'ekonomi'))
);

-- ------------------------------------------------------------
-- D. JEJAK PEMBANGKITAN & TURUNAN
-- ------------------------------------------------------------

CREATE TABLE generations (
    generation_id     TEXT PRIMARY KEY,
    tweet_id          TEXT NOT NULL UNIQUE REFERENCES tweets(tweet_id),   -- 1:1
    model_id          TEXT NOT NULL REFERENCES llm_models(model_id),
    prompt_id         TEXT NOT NULL REFERENCES prompts(prompt_id),
    variation_no      INTEGER NOT NULL CHECK (variation_no BETWEEN 1 AND 3),
    temperature       REAL NOT NULL CHECK (temperature BETWEEN 0 AND 2),
    seed              INTEGER,
    api_request_id    TEXT,
    tokens_in         INTEGER CHECK (tokens_in >= 0),
    tokens_out        INTEGER CHECK (tokens_out >= 0),
    cost_usd          REAL CHECK (cost_usd >= 0),
    generated_at      TIMESTAMP NOT NULL,
    finish_reason     TEXT,
    UNIQUE (model_id, prompt_id, variation_no)
);

CREATE TABLE perturbations (
    perturbation_id      TEXT PRIMARY KEY,
    source_tweet_id      TEXT NOT NULL REFERENCES tweets(tweet_id),
    derived_tweet_id     TEXT NOT NULL UNIQUE REFERENCES tweets(tweet_id),
    perturbation_type    TEXT NOT NULL
                         CHECK (perturbation_type IN ('truncate', 'paraphrase', 'typo', 'slang', 'combo')),
    paraphraser_model_id TEXT REFERENCES llm_models(model_id),          -- wajib jika paraphrase
    params_json          TEXT,
    CHECK (source_tweet_id <> derived_tweet_id),
    CHECK (perturbation_type <> 'paraphrase' OR paraphraser_model_id IS NOT NULL)
);

-- ------------------------------------------------------------
-- E. ANOTASI MANUAL (D5)
-- ------------------------------------------------------------

CREATE TABLE annotators (
    annotator_id      TEXT PRIMARY KEY,
    code              TEXT NOT NULL UNIQUE,             -- 'A1', 'A2'
    role              TEXT CHECK (role IN ('peneliti', 'asisten'))
);

CREATE TABLE annotations (
    annotation_id     TEXT PRIMARY KEY,
    tweet_id          TEXT NOT NULL REFERENCES tweets(tweet_id),
    annotator_id      TEXT NOT NULL REFERENCES annotators(annotator_id),
    label_stage1      TEXT NOT NULL
                      CHECK (label_stage1 IN ('human', 'classic_bot', 'llm', 'unsure')),
    label_model       TEXT
                      CHECK (label_model IN ('claude', 'chatgpt', 'gemini', 'grok',
                                             'deepseek', 'open_weight', 'unknown')),
    confidence        INTEGER CHECK (confidence BETWEEN 1 AND 5),
    is_adjudicated    BOOLEAN NOT NULL DEFAULT FALSE,
    annotated_at      TIMESTAMP NOT NULL,
    UNIQUE (tweet_id, annotator_id, is_adjudicated)
);

-- ------------------------------------------------------------
-- F. EKSPERIMEN
-- ------------------------------------------------------------

CREATE TABLE runs (
    run_id            TEXT PRIMARY KEY,
    stage             TEXT NOT NULL
                      CHECK (stage IN ('stage1', 'stage2', 'baseline', 'zero_shot')),
    dataset_version   TEXT NOT NULL REFERENCES dataset_versions(dataset_version),
    base_model        TEXT NOT NULL,                    -- indobertweet, indobert, xlmr, tfidf_lr, binoculars, ...
    hyperparams_json  TEXT,
    seed              INTEGER NOT NULL,
    git_commit        TEXT NOT NULL,
    started_at        TIMESTAMP NOT NULL,
    finished_at       TIMESTAMP,
    CHECK (finished_at IS NULL OR finished_at >= started_at)
);

CREATE TABLE predictions (
    prediction_id     TEXT PRIMARY KEY,
    run_id            TEXT NOT NULL REFERENCES runs(run_id),
    tweet_id          TEXT NOT NULL REFERENCES tweets(tweet_id),
    predicted_label   TEXT NOT NULL,
    probs_json        TEXT NOT NULL,                    -- {"human":0.1,"classic_bot":0.05,"llm":0.85}
    max_prob          REAL NOT NULL CHECK (max_prob BETWEEN 0 AND 1),
    is_correct        BOOLEAN,                          -- NULL untuk data lapangan D1
    UNIQUE (run_id, tweet_id)
);

CREATE TABLE metrics (
    metric_id         TEXT PRIMARY KEY,
    run_id            TEXT NOT NULL REFERENCES runs(run_id),
    eval_set          TEXT NOT NULL
                      CHECK (eval_set IN ('test', 'gold_D5', 'robust_D6', 'openset_D7')),
    length_bin        TEXT NOT NULL DEFAULT 'all'
                      CHECK (length_bin IN ('all', '1-10', '11-20', '21-40', '>40')),
    perturbation_type TEXT NOT NULL DEFAULT 'none'
                      CHECK (perturbation_type IN ('none', 'truncate', 'paraphrase', 'typo', 'slang', 'combo')),
    metric_name       TEXT NOT NULL
                      CHECK (metric_name IN ('macro_f1', 'accuracy', 'auroc', 'ece', 'kappa', 'precision', 'recall')),
    value             REAL NOT NULL,
    ci_low            REAL,
    ci_high           REAL,
    UNIQUE (run_id, eval_set, length_bin, perturbation_type, metric_name)
);

CREATE TABLE account_scores (
    account_id        TEXT NOT NULL REFERENCES accounts(account_id),
    run_id            TEXT NOT NULL REFERENCES runs(run_id),
    n_tweets          INTEGER NOT NULL CHECK (n_tweets > 0),
    p_human           REAL CHECK (p_human BETWEEN 0 AND 1),
    p_classic_bot     REAL CHECK (p_classic_bot BETWEEN 0 AND 1),
    p_llm             REAL CHECK (p_llm BETWEEN 0 AND 1),
    top_model_class   TEXT
                      CHECK (top_model_class IN ('claude', 'chatgpt', 'gemini', 'grok',
                                                 'deepseek', 'open_weight', 'unknown')),
    top_model_prob    REAL CHECK (top_model_prob BETWEEN 0 AND 1),
    PRIMARY KEY (account_id, run_id)
);

-- ------------------------------------------------------------
-- G. ANALISIS KOMUNIKASI
-- ------------------------------------------------------------

CREATE TABLE comm_features (
    tweet_id          TEXT PRIMARY KEY REFERENCES tweets(tweet_id),
    frame_label       TEXT,
    emotion_label     TEXT,                             -- salah satu dari 9 emosi
    emotion_score     REAL CHECK (emotion_score BETWEEN 0 AND 1),
    sentiment         TEXT CHECK (sentiment IN ('positif', 'negatif', 'netral')),
    is_sarcasm        BOOLEAN
);

CREATE TABLE network_edges (
    edge_id           TEXT PRIMARY KEY,
    source_account_id TEXT NOT NULL REFERENCES accounts(account_id),
    target_account_id TEXT NOT NULL REFERENCES accounts(account_id),
    edge_type         TEXT NOT NULL
                      CHECK (edge_type IN ('retweet', 'reply', 'mention', 'quote')),
    weight            INTEGER NOT NULL DEFAULT 1 CHECK (weight > 0),
    window_start      DATE NOT NULL,
    window_end        DATE NOT NULL,
    CHECK (window_end >= window_start),
    UNIQUE (source_account_id, target_account_id, edge_type, window_start)
);

CREATE TABLE network_metrics (
    account_id         TEXT NOT NULL REFERENCES accounts(account_id),
    window_start       DATE NOT NULL,
    degree_centrality  REAL,
    betweenness        REAL,
    eigenvector        REAL,
    community_id       TEXT,                            -- hasil Louvain / Leiden
    PRIMARY KEY (account_id, window_start)
);

-- ------------------------------------------------------------
-- H. INDEX
-- ------------------------------------------------------------

CREATE INDEX idx_tweets_account      ON tweets(account_id);
CREATE INDEX idx_tweets_dataset      ON tweets(dataset_code, origin);
CREATE INDEX idx_tweets_length       ON tweets(length_bin);
CREATE INDEX idx_generations_model   ON generations(model_id);
CREATE INDEX idx_generations_prompt  ON generations(prompt_id);
CREATE INDEX idx_perturb_source      ON perturbations(source_tweet_id);
CREATE INDEX idx_annotations_tweet   ON annotations(tweet_id);
CREATE INDEX idx_predictions_tweet   ON predictions(tweet_id);
CREATE INDEX idx_metrics_run         ON metrics(run_id, eval_set);
CREATE INDEX idx_edges_source        ON network_edges(source_account_id);
CREATE INDEX idx_edges_target        ON network_edges(target_account_id);
```

---

## 3. View untuk pelatihan dan analisis

```sql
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
```

---

## 4. Query validasi integritas

Jalankan sebelum membekukan `dataset_versions`. Setiap query harus mengembalikan **0 baris**.

```sql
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
```

---

## 5. Data awal `llm_models`

Isi `model_version` dengan string persis dari respons API saat pilot dijalankan.

```sql
INSERT INTO llm_models (model_id, model_class, provider, model_name, model_version, access_type, is_core, in_training) VALUES
('claude-core',   'claude',      'Anthropic', '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('chatgpt-core',  'chatgpt',     'OpenAI',    '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('gemini-core',   'gemini',      'Google',    '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('grok-core',     'grok',        'xAI',       '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('deepseek-core', 'deepseek',    'DeepSeek',  '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('llama-ow',      'open_weight', 'Meta',      '<nama model>', '<versi bobot>',    'local', FALSE, TRUE),
('qwen-ow',       'open_weight', 'Alibaba',   '<nama model>', '<versi bobot>',    'local', FALSE, TRUE),
('mistral-d7',    'unknown',     'Mistral',   '<nama model>', '<versi bobot>',    'local', FALSE, FALSE);
```

---

## 6. Inisialisasi dari Python

```python
import sqlite3  # atau: import duckdb
from pathlib import Path

conn = sqlite3.connect("dalang.db")
conn.execute("PRAGMA foreign_keys = ON;")
conn.executescript(Path("schema.sql").read_text(encoding="utf-8"))
conn.commit()

# DuckDB:
# con = duckdb.connect("dalang.duckdb")
# con.execute(Path("schema.sql").read_text(encoding="utf-8"))
```

Untuk hashing ID asli:

```python
import hashlib, os

SALT = os.environ["DALANG_SALT"]  # simpan di .env, jangan di-commit


def anon(raw_id: str) -> str:
    return hashlib.sha256((SALT + raw_id).encode()).hexdigest()
```

Tambahkan `DALANG_SALT=` ke file `.env`.
