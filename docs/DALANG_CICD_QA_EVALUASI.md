# CI/CD, Quality Assessment & Evaluasi — DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

Versi 1.0 · 2 Desember 2026 · Pelengkap `RULES.md`, `DALANG_SCHEMA.md`, dan PRD

---

## 1. Ringkasan

Dokumen ini mengatur tiga lapis kualitas:

| Lapis | Pertanyaan yang dijawab | Kapan berjalan |
|---|---|---|
| **A. CI (kualitas kode & data)** | Apakah kode benar, aman, dan bebas kebocoran data pribadi? | Setiap push dan pull request |
| **B. Evaluasi model** | Apakah model memenuhi target dan tidak memburuk dibanding run sebelumnya? | Setiap PR yang menyentuh `src/dalang/train/` atau `configs/train/`, plus manual |
| **C. Quality assessment riset** | Apakah riset siap dinilai reviewer Scopus Q1? | Sebelum membekukan dataset dan sebelum submit naskah |
| **D. CD (rilis)** | Bagaimana aplikasi, dataset, dan model dirilis dengan aman? | Saat tag dibuat |

```
push / PR ──► [A] lint · test · keamanan · PII scan · validasi skema
                 │
                 ├─ menyentuh train/ ──► [B] evaluasi cepat pada val beku + gate regresi
                 │
merge ke main ──► build app (staging)
                 │
tag data-v*  ──► [C] validasi integritas 6/6 ──► [D] rilis dataset ke HuggingFace
tag run-*    ──► [B] evaluasi penuh + laporan ──► [D] rilis model card
tag app-v*   ──► [D] deploy Streamlit (publik, mode tanpa Generator)
```

---

## 2. Lapis A — Continuous Integration

### 2.1 Quality gate CI

PR tidak boleh di-merge kecuali semua gate berikut hijau.

| Gate | Alat | Syarat lulus |
|---|---|---|
| Format | `ruff format --check` | Tidak ada perubahan |
| Lint | `ruff check` | 0 error |
| Type check | `mypy src/` | 0 error di `src/dalang/` |
| Unit test | `pytest` | 100% lulus |
| Coverage | `pytest-cov` | ≥ 80% untuk `src/dalang/` (≥ 95% untuk `anon.py`, `evaluate/`) |
| Rahasia | `gitleaks` | 0 temuan |
| Kerentanan dependensi | `pip-audit` | 0 kerentanan tingkat High/Critical |
| PII scan | `scripts/pii_scan.py` | 0 username, ID numerik X, atau email di diff |
| Skema SQL | `sqlite3` + `sql/schema.sql` | Skema terbentuk, view dan query validasi berjalan |
| Sinkron dokumen | `scripts/check_docs_sync.py` | Jika `sql/schema.sql` berubah, `docs/DALANG_SCHEMA.md` dan `docs/DALANG_ERD.md` ikut berubah |

### 2.2 Strategi test

| Jenis | Cakupan | Contoh test wajib |
|---|---|---|
| Unit | Fungsi murni | `anon()` deterministik dengan salt sama, berbeda dengan salt lain; `length_bin` benar di batas 10/11, 20/21, 40/41 |
| Privasi | Ingest dan log | Teks dengan `@username` keluar sebagai `[USER]`; URL jadi `[URL]`; log tidak memuat teks mentah |
| Kebocoran data | Split | Tidak ada `account_id` yang muncul di dua split; model `in_training=false` tidak ada di train/val |
| Generator | Klien API (dengan mock) | `model_version` disalin dari respons; retry berhenti di 5; plafon biaya menghentikan batch; penolakan model tercatat sebagai `finish_reason` |
| Perturbasi | `perturb/` | Truncate menghasilkan `n_words` sesuai target; parafrase mencatat `paraphraser_model_id` |
| Evaluasi | `evaluate/` | Macro-F1 sama dengan scikit-learn; bootstrap CI memuat nilai titik; ECE = 0 untuk prediksi terkalibrasi sempurna |
| Integrasi | Pipeline kecil end-to-end | 50 tweet fixture → DB → latih model kecil → metrik tersimpan di `metrics` dengan `run_id` |
| UI (smoke) | Streamlit | Setiap halaman terbuka tanpa error; tahap 2 terlipat jika p(LLM) < 0,5; peringatan muncul untuk < 11 kata |

Semua test memakai **fixture sintetis** di `tests/fixtures/`. Tidak ada data D1 asli di repo atau di CI.

### 2.3 Pre-commit (lokal)

`.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.21.2
    hooks:
      - id: gitleaks
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks:
      - id: check-added-large-files
        args: [--maxkb=1024]
      - id: check-yaml
      - id: end-of-file-fixer
      - id: detect-private-key
  - repo: local
    hooks:
      - id: pii-scan
        name: PII scan (username, ID X, email)
        entry: python scripts/pii_scan.py
        language: system
        types: [text]
```

Versi `rev` di atas adalah titik awal; perbarui dengan `pre-commit autoupdate`.

### 2.4 Workflow CI

`.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - name: Install
        run: pip install -e ".[dev]"
      - name: Ruff format
        run: ruff format --check .
      - name: Ruff lint
        run: ruff check .
      - name: Mypy
        run: mypy src/
      - name: Tests + coverage
        run: pytest --cov=src/dalang --cov-report=xml --cov-fail-under=80
      - name: Dependency audit
        run: pip-audit --strict
      - name: PII scan
        run: python scripts/pii_scan.py --diff origin/main
      - name: Schema check
        run: python scripts/check_schema.py sql/schema.sql sql/views.sql sql/validation.sql
      - name: Docs sync
        run: python scripts/check_docs_sync.py --base origin/main

  secrets:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

### 2.5 Pemindai PII sederhana

`scripts/pii_scan.py` menolak commit jika menemukan pola berikut di file teks yang berubah (kecuali `tests/fixtures/` yang memakai data palsu bertanda `FAKE_`):

| Pola | Contoh yang ditolak |
|---|---|
| Mention X | `@` diikuti 4–15 karakter huruf/angka/underscore |
| URL status X | `x.com/.../status/<angka>` atau `twitter.com/...` |
| ID numerik panjang | Angka 15–20 digit (format ID tweet/akun X) |
| Email | Pola email umum |
| Kunci API | Prefiks kunci yang umum (ditangani gitleaks, dicek ulang di sini) |

---

## 3. Lapis B — Evaluasi model

### 3.1 Protokol evaluasi

| Set | Isi | Dipakai untuk | Aturan akses |
|---|---|---|---|
| `val` | Split validasi, per akun | Tuning, early stopping, gate regresi di CI | Bebas |
| `test` | Split uji, per akun | Angka utama naskah | **Disegel**; dibuka sekali per konfigurasi final |
| `gold_D5` | Sampel emas beranotasi dari D1 | Validitas di data lapangan | Disegel; tidak pernah untuk tuning |
| `robust_D6` | Turunan D2 (potong, parafrase, typo, slang) | Kurva ketahanan (N4) | Disegel |
| `openset_D7` | Model yang tidak dilatih | Deteksi model tidak dikenal (N3) | Disegel |

Penyegelan diterapkan dengan cara berikut: set disegel disimpan di path terpisah, dan skrip `evaluate --final` mencatat setiap pembukaan di tabel `runs` (stage `final_eval`). Lebih dari satu pembukaan untuk konfigurasi yang sama wajib dijelaskan di naskah.

### 3.2 Target dan ambang

| Metrik | Set | Target awal | Ambang minimum (gagal jika di bawah) |
|---|---|---|---|
| Macro-F1 tahap 1 | `test` | ≥ 0,85 | 0,70 |
| Macro-F1 tahap 1 | `gold_D5` | Dilaporkan | — (ini uji kesenjangan sintetis vs lapangan) |
| Macro-F1 tahap 2 (7 kelas) | `test`, per `length_bin` | Dilaporkan per bin | Di atas acak (1/7 ≈ 0,14) dengan CI tidak menyentuh 0,14 |
| AUROC open-set | `openset_D7` | ≥ 0,75 | 0,60 |
| ECE | `test` | ≤ 0,05 | 0,10 (di atasnya UI menampilkan banner kalibrasi buruk) |
| Cohen's kappa | `gold_D5` | ≥ 0,70 | 0,60 (di bawahnya panduan anotasi direvisi) |
| Penurunan macro-F1 akibat gangguan | `robust_D6` | Dilaporkan sebagai kurva | — |

Target awal bukan klaim. Angka final ditetapkan setelah baseline pertama selesai, lalu dikunci di `configs/eval_targets.yaml` sebelum `test` dibuka.

### 3.3 Baseline wajib

1. Kelas mayoritas dan tebakan acak berimbang.
2. TF-IDF (n-gram kata + karakter) + regresi logistik.
3. Detektor zero-shot: Binoculars dan Fast-DetectGPT (untuk tahap 1 bagian LLM vs bukan).
4. Replikasi metode Sun et al. (fine-tune embedding untuk atribusi) pada data Indonesia.
5. Model utama: IndoBERTweet; pembanding: IndoBERT, XLM-R.

### 3.4 Uji statistik

| Pertanyaan | Uji | Laporan |
|---|---|---|
| Model A lebih baik dari B pada set yang sama? | McNemar (per tweet) + bootstrap berpasangan untuk selisih macro-F1 | p-value + CI selisih |
| Akurasi menurun seiring panjang teks (H2)? | Regresi logistik akurasi ~ panjang (kata), atau uji tren Cochran–Armitage | Koefisien + CI |
| Tiga kelas lebih baik dari biner (H1)? | Bootstrap berpasangan pada subset yang sebanding | Selisih + CI |
| Akun LLM berbeda dari manusia dalam emosi/framing (H3)? | Chi-square / Mann–Whitney + ukuran efek (Cramér's V, Cliff's delta) | Efek + CI, koreksi Holm untuk banyak uji |
| Stabilitas antar seed | Rata-rata ± simpangan baku dari ≥ 3 seed | — |

### 3.5 Gate regresi di CI

Workflow `eval.yml` berjalan jika PR menyentuh `src/dalang/train/`, `src/dalang/evaluate/`, atau `configs/train/`. Data latih diambil dari HuggingFace private dengan `HF_TOKEN` (GitHub Secrets).

| Aturan | Nilai |
|---|---|
| Set | `val` beku (tidak pernah `test`) |
| Model | Konfigurasi "cepat" (subset 20%, 1 epoch) agar selesai < 30 menit |
| Pembanding | Run referensi terakhir di `main` (`outputs/reference/val_metrics.json`) |
| Gagal jika | Macro-F1 tahap 1 atau tahap 2 turun > 0,02, atau ECE naik > 0,02 |
| Output | Komentar di PR: tabel metrik per bin + selisih terhadap referensi |

`.github/workflows/eval.yml`:

```yaml
name: Eval regression

on:
  pull_request:
    paths:
      - "src/dalang/train/**"
      - "src/dalang/evaluate/**"
      - "configs/train/**"
  workflow_dispatch:

jobs:
  quick-eval:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
          cache: pip
      - name: Install
        run: pip install -e ".[train]"
      - name: Fetch frozen val set
        env:
          HF_TOKEN: ${{ secrets.HF_TOKEN }}
        run: python scripts/fetch_split.py --split val --out data/processed/
      - name: Quick train + eval
        run: python -m dalang.evaluate.quick --config configs/train/quick.yaml --out outputs/ci/
      - name: Regression gate
        run: python scripts/regression_gate.py outputs/ci/val_metrics.json outputs/reference/val_metrics.json --max-drop 0.02
      - name: Comment metrics on PR
        if: always() && github.event_name == 'pull_request'
        uses: marocchino/sticky-pull-request-comment@v2
        with:
          path: outputs/ci/report.md
```

Pelatihan penuh (3 seed, semua data) tidak dijalankan di GitHub Actions. Jalankan di Colab, Kaggle, atau server GPU, lalu unggah hasilnya ke tabel `runs` dan `metrics`.

### 3.6 Laporan evaluasi per run

Setiap run final menghasilkan `outputs/reports/<run_id>.md` berisi:

1. Identitas: `run_id`, `dataset_version`, `git_commit`, seed, hyperparameter.
2. Tabel metrik per set × `length_bin` × `perturbation_type`, dengan CI.
3. Grafik: kurva macro-F1 per panjang teks (dengan garis acak), matriks kebingungan 7×7, kurva ROC open-set, diagram reliabilitas (kalibrasi).
4. Perbandingan dengan baseline + hasil uji statistik.
5. Analisis kesalahan: 20 contoh salah klasifikasi (parafrase, tanpa ID) dikelompokkan berdasarkan pola.
6. Kata khas per model (SHAP) sebagai bahan pembahasan.

---

## 4. Lapis C — Quality assessment riset

### 4.1 Kualitas data (sebelum membekukan `dataset_version`)

| Dimensi | Pemeriksaan | Syarat |
|---|---|---|
| Kelengkapan | Matriks prompt lengkap untuk 5 model inti | ≥ 99% dari 1.080 kombinasi × 3 variasi |
| Keseimbangan | Jumlah tweet per kelas model | Selisih antar kelas ≤ 10% |
| Integritas | `sql/validation.sql` | 6/6 query mengembalikan 0 baris |
| Duplikasi | Tweet identik atau nyaris identik (MinHash, Jaccard ≥ 0,9) dalam D2 | ≤ 1%; duplikat lintas split = 0 |
| Bahasa | Deteksi bahasa pada D2 | ≥ 98% terdeteksi bahasa Indonesia |
| Penolakan model | Proporsi `finish_reason` penolakan per model | Dicatat dan dilaporkan; tidak dibuang diam-diam |
| Distribusi panjang | Histogram `n_words` per model | Semua model punya sampel di setiap `length_bin` |
| Privasi | PII scan pada seluruh tabel `tweets` | 0 temuan |
| Pemeriksaan manual | 50 tweet acak per model dibaca manusia | Catatan kualitas tersimpan di `docs/qa/` |

Hasil pemeriksaan disimpan sebagai **data card** (`docs/DATA_CARD.md`): sumber, cara pembangkitan, statistik, batasan, lisensi, dan larangan penggunaan.

### 4.2 Kualitas model

Setiap model yang dirilis punya **model card** (`docs/MODEL_CARD.md`): tujuan dan batas penggunaan, data latih, metrik per set dan per panjang teks, kalibrasi, kelompok yang kinerjanya rendah (teks pendek, campur bahasa daerah), dan peringatan bahwa output tidak boleh dipakai untuk menuduh akun perorangan.

### 4.3 Checklist kesiapan Scopus Q1

**Novelty & posisi**
- [ ] Kueri Scopus/WoS dijalankan ulang ≤ 1 bulan sebelum submit; klaim N1–N5 masih berlaku
- [ ] Peta bibliometrik VOSviewer di bab tinjauan pustaka
- [ ] Tabel perbandingan dengan studi terdekat (dari PRD bagian 2) diperbarui

**Metodologi**
- [ ] Pertanyaan penelitian dan hipotesis H1–H3 dinyatakan sebelum `test` dibuka (pre-registrasi internal bertanggal di repo)
- [ ] Split per akun, set uji disegel, jumlah pembukaan set uji dilaporkan
- [ ] Baseline lengkap (bagian 3.3)
- [ ] Minimal 3 seed; CI bootstrap untuk semua angka utama
- [ ] Uji statistik dan ukuran efek sesuai bagian 3.4, dengan koreksi uji berganda
- [ ] Kappa anotasi dilaporkan dengan panduan anotasi di lampiran

**Validitas**
- [ ] Kesenjangan sintetis vs lapangan (`test` vs `gold_D5`) dilaporkan dan dibahas
- [ ] Ancaman validitas ditulis: model yang di-fine-tune buzzer, versi model berubah, label lapangan tidak pasti, bias persona prompt
- [ ] Hasil negatif dan batas teks pendek dilaporkan (N4)

**Reprodusibilitas**
- [ ] Kode publik di GitHub dengan tag rilis
- [ ] Dataset sintetis D2/D6/D7 di HuggingFace dengan data card dan DOI (Zenodo)
- [ ] `model_version` setiap API tercatat di dataset
- [ ] Satu perintah (`make reproduce`) membangun ulang tabel dan grafik naskah dari dataset yang dirilis

**Etika**
- [ ] Izin komisi etik penelitian
- [ ] Pernyataan etika: tujuan data sintetis, penyimpanan offline, anonimisasi, larangan identifikasi perorangan, kepatuhan kebijakan penyedia API
- [ ] Kutipan tweet di naskah diparafrase
- [ ] Pernyataan penggunaan AI dalam penulisan, sesuai kebijakan jurnal tujuan

### 4.4 Rubrik penilaian mandiri

Nilai setiap aspek 1–4 sebelum submit. Target: tidak ada aspek bernilai di bawah 3.

| Aspek | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| Novelty | Mengulang studi lain | Konteks baru saja | Metode atau temuan baru di satu dimensi | N1–N5 terbukti dan tervalidasi |
| Rigor metodologi | Tanpa baseline | Baseline sebagian | Baseline lengkap, 1 seed | Baseline lengkap, ≥ 3 seed, uji statistik, CI |
| Validitas eksternal | Hanya sintetis | Sintetis + contoh lapangan | Sampel emas beranotasi | Sampel emas + kappa ≥ 0,70 + analisis kesenjangan |
| Reprodusibilitas | Kode tertutup | Kode publik | Kode + data publik | Kode + data + `make reproduce` + DOI |
| Etika | Tidak dibahas | Disebut singkat | Izin etik + anonimisasi | Lengkap + pagar etika di aplikasi |
| Kontribusi komunikasi | Tidak ada | Deskriptif | Uji H3 dengan ukuran efek | H3 + kerangka "Computational Propaganda 2.0" |

---

## 5. Lapis D — Continuous Delivery

### 5.1 Jenis rilis

| Tag | Yang dirilis | Tujuan | Syarat |
|---|---|---|---|
| `data-vX.Y` | Dataset sintetis D2, D6, D7 + data card | HuggingFace (publik) + arsip Zenodo (DOI) | Validasi integritas 6/6, PII scan 0, persetujuan peneliti |
| `run-<run_id>` | Bobot model + model card + laporan evaluasi | HuggingFace (model repo) | Evaluasi penuh selesai, laporan `<run_id>.md` lengkap |
| `app-vX.Y.Z` | Aplikasi Streamlit DALANG | Staging lalu publik | CI hijau, smoke test UI lulus, mode publik aktif |

D1 (korpus MBG asli) **tidak pernah** dirilis lewat CD.

### 5.2 Lingkungan aplikasi

| Lingkungan | Pemicu | Isi | Akses |
|---|---|---|---|
| Lokal | Manual | Semua layar, data lengkap | Peneliti |
| Staging | Merge ke `main` | Semua layar, data contoh | Tim riset (password) |
| Publik | Tag `app-v*` | Tanpa layar Generator, tanpa ekspor akun, data agregat saja | Umum |

Mode publik dikendalikan variabel `DALANG_MODE=public`; di mode ini layar Generator dan fitur ekspor akun tidak dimuat sama sekali (bukan sekadar disembunyikan).

### 5.3 Workflow rilis

`.github/workflows/release.yml`:

```yaml
name: Release

on:
  push:
    tags:
      - "data-v*"
      - "run-*"
      - "app-v*"

jobs:
  release-data:
    if: startsWith(github.ref_name, 'data-v')
    runs-on: ubuntu-latest
    environment: release
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - name: Integrity validation (6/6)
        env:
          HF_TOKEN: ${{ secrets.HF_TOKEN }}
        run: python scripts/validate_release.py --tag ${{ github.ref_name }}
      - name: PII scan on release files
        run: python scripts/pii_scan.py --path release/
      - name: Push dataset to HuggingFace
        env:
          HF_TOKEN: ${{ secrets.HF_TOKEN }}
        run: python scripts/publish_dataset.py --tag ${{ github.ref_name }} --public-only

  release-model:
    if: startsWith(github.ref_name, 'run-')
    runs-on: ubuntu-latest
    environment: release
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[dev]"
      - name: Check report and model card exist
        run: python scripts/check_run_artifacts.py --run ${{ github.ref_name }}
      - name: Push model to HuggingFace
        env:
          HF_TOKEN: ${{ secrets.HF_TOKEN }}
        run: python scripts/publish_model.py --run ${{ github.ref_name }}

  release-app:
    if: startsWith(github.ref_name, 'app-v')
    runs-on: ubuntu-latest
    environment: production
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: pip install -e ".[app,dev]"
      - name: UI smoke test (public mode)
        env:
          DALANG_MODE: public
        run: pytest tests/ui -m smoke
      - name: Create GitHub release
        uses: softprops/action-gh-release@v2
        with:
          generate_release_notes: true
```

`environment: release` dan `environment: production` diatur di GitHub dengan **required reviewers** (peneliti utama), sehingga tidak ada rilis tanpa persetujuan manual. Deploy ke Streamlit Community Cloud berjalan otomatis dari branch `release/public` yang diperbarui setelah job `release-app` lulus.

### 5.4 Rollback

| Rilis | Cara rollback |
|---|---|
| Aplikasi | Arahkan `release/public` kembali ke tag `app-v*` sebelumnya |
| Dataset | Versi lama tetap ada di HuggingFace (revisi git) dan Zenodo; tandai versi bermasalah di data card |
| Model | Tandai model card sebagai *deprecated* dengan alasan; jangan hapus |

---

## 6. Pemantauan setelah rilis

| Yang dipantau | Cara | Tindakan jika bermasalah |
|---|---|---|
| Laporan "keliru" dari pengguna Uji Teks | Tabel umpan balik (tanpa menyimpan teks kecuali diizinkan) | Tinjau mingguan; masukkan ke analisis kesalahan |
| Pergeseran distribusi input | Rata-rata panjang teks dan proporsi teks non-Indonesia per minggu | Banner di UI jika input banyak di luar cakupan model |
| Model LLM baru dirilis penyedia | Pantau catatan rilis penyedia | Uji model baru sebagai open-set; rencanakan `data-v` berikutnya |
| Error aplikasi | Log Streamlit (tanpa teks pengguna) | Perbaikan lewat `fix/` + rilis patch |

---

## 7. Ringkasan file yang perlu dibuat di repo

```
.github/workflows/ci.yml
.github/workflows/eval.yml
.github/workflows/release.yml
.pre-commit-config.yaml
configs/eval_targets.yaml
configs/train/quick.yaml
scripts/pii_scan.py
scripts/check_schema.py
scripts/check_docs_sync.py
scripts/fetch_split.py
scripts/regression_gate.py
scripts/validate_release.py
scripts/publish_dataset.py
scripts/publish_model.py
scripts/check_run_artifacts.py
outputs/reference/val_metrics.json
docs/DATA_CARD.md
docs/MODEL_CARD.md
docs/qa/
tests/fixtures/
Makefile                      # target: lint, test, eval-quick, reproduce
```
