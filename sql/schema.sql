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
