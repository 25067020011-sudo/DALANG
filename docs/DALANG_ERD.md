# ERD — DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

*DALANG = Detection of AI-Led Accounts and Narrative Generators*

Versi 1.0 · 2 Desember 2026

---

## 1. Ringkasan

Basis data DALANG menyimpan empat kelompok data:

| Kelompok | Tabel | Fungsi |
|---|---|---|
| **A. Data sumber** | `dataset_versions`, `accounts`, `tweets` | Korpus MBG (D1), data manusia (D4), bot klasik (D3), dan semua tweet sintetis dalam satu tabel tweet |
| **B. Pembangkitan sintetis** | `llm_models`, `prompts`, `generations`, `perturbations` | Jejak lengkap tweet sintetis: model, versi, prompt, seed, dan turunan uji ketahanan (D2, D6, D7) |
| **C. Label & eksperimen** | `annotators`, `annotations`, `runs`, `predictions`, `metrics`, `account_scores` | Anotasi manual (D5), hasil classifier tahap 1 dan 2, metrik per rentang panjang dan per gangguan |
| **D. Analisis komunikasi** | `comm_features`, `network_edges`, `network_metrics` | Framing, emosi (9 emosi), sentiment, dan struktur jaringan untuk RQ3 |

Prinsip desain:
- **Satu tabel `tweets` untuk semua sumber.** Tweet asli dan sintetis dibedakan oleh `dataset_code` dan `origin`, sehingga pipeline pelatihan membaca dari satu tempat.
- **Label model pasti hanya dari `generations`.** Label tahap 2 untuk data sintetis diturunkan dari model yang benar-benar membangkitkannya, bukan dari anotasi manusia.
- **Privasi sejak desain (UU PDP).** Username dan ID asli X tidak pernah disimpan mentah; yang disimpan hanya hash.
- **Split per akun.** Kolom `split` ditetapkan di level akun agar gaya satu akun tidak bocor antara data latih dan uji.

---

## 2. Diagram ERD

```mermaid
erDiagram
    DATASET_VERSIONS ||--o{ TWEETS : "membekukan"
    ACCOUNTS ||--o{ TWEETS : "memposting"
    TWEETS ||--o| GENERATIONS : "dibangkitkan oleh"
    LLM_MODELS ||--o{ GENERATIONS : "membangkitkan"
    PROMPTS ||--o{ GENERATIONS : "dipakai di"
    TWEETS ||--o{ PERTURBATIONS : "sumber"
    TWEETS ||--o| PERTURBATIONS : "hasil turunan"
    LLM_MODELS ||--o{ PERTURBATIONS : "memparafrase"
    TWEETS ||--o{ ANNOTATIONS : "dilabeli"
    ANNOTATORS ||--o{ ANNOTATIONS : "membuat"
    DATASET_VERSIONS ||--o{ RUNS : "dipakai di"
    RUNS ||--o{ PREDICTIONS : "menghasilkan"
    TWEETS ||--o{ PREDICTIONS : "diprediksi"
    RUNS ||--o{ METRICS : "dievaluasi"
    RUNS ||--o{ ACCOUNT_SCORES : "mengagregasi"
    ACCOUNTS ||--o{ ACCOUNT_SCORES : "diberi skor"
    TWEETS ||--o| COMM_FEATURES : "dianalisis"
    ACCOUNTS ||--o{ NETWORK_EDGES : "sumber edge"
    ACCOUNTS ||--o{ NETWORK_EDGES : "target edge"
    ACCOUNTS ||--o{ NETWORK_METRICS : "diukur"

    DATASET_VERSIONS {
        string dataset_version PK "contoh: v1.0-2026-12"
        string codes "D1,D2,...D7"
        datetime frozen_at
        string content_hash "SHA-256 seluruh isi"
        string hf_repo "repo HuggingFace"
        string visibility "public | private"
        string notes
    }

    ACCOUNTS {
        string account_id PK "hash SHA-256 + salt"
        string origin "real | synthetic"
        string source_dataset "D1 | D3 | D4 | D2"
        datetime created_at
        int followers_count
        int following_count
        int statuses_count
        boolean verified
        string profile_lang
        string label_stage1 "human | classic_bot | llm | unknown"
        string label_source "generation | heuristic | annotation | pre2022"
        string split "train | val | test | field"
    }

    TWEETS {
        string tweet_id PK "hash untuk data asli, UUID untuk sintetis"
        string account_id FK
        string dataset_version FK
        string dataset_code "D1 sampai D7"
        string origin "real | synthetic | perturbed"
        text text_clean
        datetime posted_at
        string lang
        int n_words
        string length_bin "1-10 | 11-20 | 21-40 | >40"
        string tweet_type "original | reply | quote | retweet"
        string reply_to_tweet_id
        string topic_mbg "anggaran | keracunan | SPPG | gizi | politik | ekonomi"
    }

    LLM_MODELS {
        string model_id PK "contoh: claude-x-2026-11"
        string model_class "claude | chatgpt | gemini | grok | deepseek | open_weight | unknown"
        string provider "Anthropic | OpenAI | Google | xAI | DeepSeek | Meta | Alibaba | lainnya"
        string model_name
        string model_version "persis seperti dikembalikan API"
        string access_type "api | local"
        boolean is_core "true untuk 5 model inti"
        boolean in_training "false untuk set open-set D7"
    }

    PROMPTS {
        string prompt_id PK
        string topic
        string stance "pro | kontra | netral | sarkas"
        string persona "mahasiswa | ibu_rumah_tangga | pegawai | pengamat | anonim"
        string style "baku | santai | campur_daerah"
        string length_target "1_kalimat | 2_3_kalimat | utas"
        text template_text
        string prompt_hash
    }

    GENERATIONS {
        string generation_id PK
        string tweet_id FK "UNIQUE"
        string model_id FK
        string prompt_id FK
        int variation_no "1 sampai 3"
        float temperature
        int seed
        string api_request_id
        int tokens_in
        int tokens_out
        float cost_usd
        datetime generated_at
        string finish_reason
    }

    PERTURBATIONS {
        string perturbation_id PK
        string source_tweet_id FK
        string derived_tweet_id FK "UNIQUE"
        string perturbation_type "truncate | paraphrase | typo | slang | combo"
        string paraphraser_model_id FK "nullable"
        string params_json
    }

    ANNOTATORS {
        string annotator_id PK
        string code "A1, A2"
        string role "peneliti | asisten"
    }

    ANNOTATIONS {
        string annotation_id PK
        string tweet_id FK
        string annotator_id FK
        string label_stage1 "human | classic_bot | llm | unsure"
        string label_model "nullable, hanya jika yakin"
        int confidence "1 sampai 5"
        boolean is_adjudicated "label final setelah diskusi"
        datetime annotated_at
    }

    RUNS {
        string run_id PK
        string stage "stage1 | stage2 | baseline | zero_shot"
        string dataset_version FK
        string base_model "indobertweet | indobert | xlmr | tfidf_lr | binoculars"
        string hyperparams_json
        int seed
        string git_commit
        datetime started_at
        datetime finished_at
    }

    PREDICTIONS {
        string prediction_id PK
        string run_id FK
        string tweet_id FK
        string predicted_label
        string probs_json "probabilitas per kelas"
        float max_prob
        boolean is_correct "null untuk data lapangan"
    }

    METRICS {
        string metric_id PK
        string run_id FK
        string eval_set "test | gold_D5 | robust_D6 | openset_D7"
        string length_bin "all | 1-10 | 11-20 | 21-40 | >40"
        string perturbation_type "none | truncate | paraphrase | typo | slang"
        string metric_name "macro_f1 | accuracy | auroc | ece | kappa"
        float value
        float ci_low
        float ci_high
    }

    ACCOUNT_SCORES {
        string account_id PK, FK
        string run_id PK, FK
        int n_tweets
        float p_human
        float p_classic_bot
        float p_llm
        string top_model_class
        float top_model_prob
    }

    COMM_FEATURES {
        string tweet_id PK, FK
        string frame_label "misal: anggaran, kesehatan, politik"
        string emotion_label "9 emosi"
        float emotion_score
        string sentiment "positif | negatif | netral"
        boolean is_sarcasm
    }

    NETWORK_EDGES {
        string edge_id PK
        string source_account_id FK
        string target_account_id FK
        string edge_type "retweet | reply | mention | quote"
        int weight
        date window_start
        date window_end
    }

    NETWORK_METRICS {
        string account_id PK, FK
        date window_start PK
        float degree_centrality
        float betweenness
        float eigenvector
        string community_id "Louvain / Leiden"
    }
```

---

## 3. Kamus data per tabel

### A. Data sumber

**`dataset_versions`** — satu baris per pembekuan data. Setiap `run` merujuk ke versi ini, sehingga setiap angka di naskah bisa dilacak ke isi data yang tepat.

**`accounts`**
| Kolom | Keterangan |
|---|---|
| `account_id` | Hash SHA-256 dari ID X + salt rahasia. Salt disimpan di `.env`, tidak di database. Akun sintetis memakai UUID. |
| `origin` | `real` untuk akun X, `synthetic` untuk akun semu yang menampung tweet D2. |
| `label_stage1` | Label kebenaran tahap 1. Untuk D1 umumnya `unknown`, kecuali yang masuk sampel emas D5. |
| `label_source` | Asal label: `generation` (D2, pasti), `heuristic` (D3, TOPENG), `annotation` (D5), `pre2022` (D4). |
| `split` | Ditetapkan **per akun**, bukan per tweet. Data lapangan D1 diberi `field`. |

**`tweets`**
| Kolom | Keterangan |
|---|---|
| `dataset_code` | D1 korpus MBG · D2 sintetis · D3 bot klasik · D4 manusia pra-2022 · D5 sampel emas (subset D1) · D6 ketahanan · D7 open-set |
| `text_clean` | Teks setelah normalisasi; URL dan mention diganti token `[URL]` dan `[USER]`. |
| `length_bin` | Rentang panjang untuk kurva memudarnya sidik jari (klaim N4). |

### B. Pembangkitan sintetis

**`llm_models`** — tujuh `model_class`: lima model inti (`claude`, `chatgpt`, `gemini`, `grok`, `deepseek`), `open_weight` (Llama, Qwen), dan `unknown` (model D7 yang sengaja tidak dipakai saat latih; `in_training = false`).

**`prompts`** — matriks 6 topik × 4 stance × 5 persona × 3 gaya × 3 panjang = 1.080 kombinasi. Prompt yang sama dikirim ke setiap model.

**`generations`** — relasi 1:1 dengan `tweets` sintetis. Inilah sumber label tahap 2 yang pasti. `model_version` disalin persis dari respons API.

**`perturbations`** — menghubungkan tweet asal dengan tweet turunannya (D6). Paraphrase lintas model mencatat `paraphraser_model_id` agar efek "dicuci model lain" bisa dianalisis.

### C. Label & eksperimen

**`annotations`** — minimal dua anotator per tweet di D5. Cohen's kappa dihitung dari baris dengan `is_adjudicated = false`; label final memakai `is_adjudicated = true`.

**`runs` → `predictions` → `metrics`** — setiap pelatihan atau evaluasi adalah satu `run`. Metrik disimpan per `eval_set` × `length_bin` × `perturbation_type`, lengkap dengan interval kepercayaan bootstrap.

**`account_scores`** — agregasi prediksi tweet ke level akun untuk data lapangan D1. Hanya dilaporkan agregat; tidak ada akun yang disebut namanya.

### D. Analisis komunikasi

**`comm_features`** — framing, 9 emosi, sentiment, dan sarkasme per tweet, untuk membandingkan akun manusia dan akun LLM (RQ3, H3).

**`network_edges` / `network_metrics`** — jaringan retweet, reply, mention, dan quote per jendela waktu; sentralitas dan komunitas (Louvain/Leiden) per akun.

---

## 4. Enum utama

| Enum | Nilai |
|---|---|
| `label_stage1` | `human`, `classic_bot`, `llm`, `unknown` |
| `model_class` | `claude`, `chatgpt`, `gemini`, `grok`, `deepseek`, `open_weight`, `unknown` |
| `dataset_code` | `D1`–`D7` |
| `length_bin` | `1-10`, `11-20`, `21-40`, `>40` |
| `perturbation_type` | `none`, `truncate`, `paraphrase`, `typo`, `slang`, `combo` |
| `eval_set` | `test`, `gold_D5`, `robust_D6`, `openset_D7` |
| `stance` | `pro`, `kontra`, `netral`, `sarkas` |

---

## 5. Aturan integritas

1. Tweet dengan `origin = synthetic` **wajib** punya tepat satu baris `generations`.
2. Tweet dengan `origin = perturbed` **wajib** punya tepat satu baris `perturbations` sebagai `derived_tweet_id`.
3. Semua tweet milik satu `account_id` berada di `split` yang sama.
4. Tweet dari model dengan `in_training = false` hanya boleh muncul di `eval_set = openset_D7`.
5. `dataset_versions` yang sudah dipakai `runs` tidak boleh diubah; perubahan data = versi baru.
6. Tidak ada kolom yang menyimpan username, ID X, atau teks yang bisa dipakai menelusuri akun asli tanpa salt.

---

## 6. Implementasi yang disarankan

- **Tahap riset:** SQLite atau DuckDB (satu file, mudah dibawa) + Parquet untuk teks besar.
- **Jika dashboard TOPENG butuh multi-pengguna:** PostgreSQL.
- **Rilis publik:** tabel `tweets` (D2, D6, D7), `generations`, `prompts`, `llm_models`, dan `perturbations` diekspor ke HuggingFace. Tabel yang memuat D1 tetap private.
