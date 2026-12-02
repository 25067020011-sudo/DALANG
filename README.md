# DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

*DALANG = Detection of AI-Led Accounts and Narrative Generators*

DALANG membedakan tiga kelas akun di X — **manusia**, **bot klasik**, dan **akun berbasis LLM** — lalu mengatribusikan tweet buatan LLM ke model asalnya: **Claude, ChatGPT, Gemini, Grok, DeepSeek**, model open-weight lain, atau model tidak dikenal. Studi kasusnya adalah perdebatan Program Makan Bergizi Gratis (MBG) di X, Maret–Mei 2026.

> **Status:** tahap fondasi. Dokumen desain lengkap; pipeline evaluasi dan test berjalan pada data dummy. Belum ada hasil riset.

## Dokumen

| Dokumen | Isi |
|---|---|
| [`RULES.md`](RULES.md) | Aturan kerja proyek (juga disalin sebagai `CLAUDE.md`) |
| [`docs/PRD.md`](docs/PRD.md) | PRD: novelty, RQ, dataset, instalasi, risiko |
| [`docs/DALANG_ERD.md`](docs/DALANG_ERD.md) | ERD 16 tabel (Mermaid) + kamus data |
| [`docs/DALANG_SCHEMA.md`](docs/DALANG_SCHEMA.md) | DDL SQLite/DuckDB, view, query validasi |
| [`docs/DALANG_UIUX_MATERIAL3.md`](docs/DALANG_UIUX_MATERIAL3.md) | Desain UI/UX Material 3 |
| [`docs/DALANG_CICD_QA_EVALUASI.md`](docs/DALANG_CICD_QA_EVALUASI.md) | CI/CD, protokol evaluasi, checklist Q1 |
| [`docs/DALANG_TES_DATA_EVALUASI.md`](docs/DALANG_TES_DATA_EVALUASI.md) | Tes data & evaluasi dengan data dummy |
| [`docs/DALANG_SOTA.md`](docs/DALANG_SOTA.md) | Perbandingan state-of-the-art & posisi DALANG |

## Mulai

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env          # isi kunci API dan DALANG_SALT

pytest -q                     # 21 test
python scripts/check_schema.py
python -m dalang.evaluate.core tests/fixtures/predictions_fixture.csv \
       tests/fixtures/annotations_fixture.csv outputs/reports/
```

## Struktur

```
sql/            schema, view, query validasi, data awal model
src/dalang/     ingest · generate · perturb · train · evaluate · analysis · app
tests/          test + fixture dummy (prefiks FAKE_)
configs/        konfigurasi prompt, model, pelatihan
docs/           dokumen desain
data/           TIDAK di-commit
outputs/        laporan dan grafik (nama file memuat run_id)
```

## Etika

Data lapangan dianonimkan (hash + salt) dan hanya dilaporkan agregat. Tweet sintetis hanya untuk melatih detektor dan tidak pernah diunggah ke media sosial. Output model adalah estimasi probabilistik, bukan tuduhan terhadap akun perorangan. Lihat `RULES.md` bagian 0.

## Peneliti

Indri Anjar Kartika Sari — Magister Ilmu Komunikasi, UPN "Veteran" Jawa Timur · ORCID [0009-0003-6993-5226](https://orcid.org/0009-0003-6993-5226)
