# RULES — DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

*DALANG = Detection of AI-Led Accounts and Narrative Generators*

Versi 1.0 · 2 Desember 2026

File ini adalah aturan kerja proyek DALANG untuk semua kontributor: peneliti, asisten, dan AI coding assistant (Claude Code, Cursor, Copilot). Taruh di root repo. Jika memakai Claude Code, salin atau tautkan juga sebagai `CLAUDE.md`.

Dokumen acuan: `PRD` (Claude Docs) · `DALANG_ERD.md` · `DALANG_SCHEMA.md` · `DALANG_UIUX_MATERIAL3.md`

---

## 0. Aturan emas (tidak boleh dilanggar)

1. **Jangan pernah mengarang hasil.** Angka metrik, akurasi, persentase, dan kutipan hanya boleh berasal dari run yang benar-benar dijalankan. Placeholder ditulis `TBD`, bukan angka karangan.
2. **Jangan simpan identitas asli.** Username, ID X, nama tampilan, dan foto profil tidak boleh masuk database, log, notebook, atau commit. Semua ID asli di-hash dengan `DALANG_SALT`.
3. **Label model hanya dari `generations`.** Label tahap 2 untuk data sintetis diambil dari model yang benar-benar membangkitkannya, tidak pernah dari tebakan atau anotasi.
4. **Split per akun, dibekukan sebelum pelatihan.** Data uji tidak boleh disentuh selama tuning.
5. **Tweet sintetis tidak pernah diunggah ke media sosial.** Data sintetis hanya untuk melatih dan menguji detektor.
6. **Tidak ada tuduhan perorangan.** Output publik hanya agregat. Tidak ada fitur, tabel, atau kalimat yang menyebut akun tertentu sebagai buzzer atau akun AI.
7. **Kunci API tidak pernah di-commit.** Semua rahasia di `.env`, dan `.env` ada di `.gitignore`.

Jika sebuah permintaan bertentangan dengan aturan emas, berhenti dan tanyakan dulu.

---

## 1. Konteks proyek

- **Tujuan:** membedakan tiga kelas akun (manusia, bot klasik, LLM), lalu mengatribusikan tweet buatan LLM ke tujuh kelas model, pada perdebatan MBG di X (Maret–Mei 2026).
- **Tujuh kelas model:** `claude`, `chatgpt`, `gemini`, `grok`, `deepseek`, `open_weight`, `unknown`.
- **Lima klaim novelty:** N1 tiga kelas bertingkat · N2 atribusi pada tweet pendek berbahasa Indonesia · N3 kelas open-weight dan open-set · N4 kurva memudarnya sidik jari per panjang teks · N5 penerapan pada wacana politik nyata plus analisis komunikasi.
- **Luaran:** artikel Scopus Q1, dataset sintetis terbuka di HuggingFace, modul DALANG di aplikasi TOPENG.

---

## 2. Struktur repo

```
dalang/
├── RULES.md                 # file ini (salin sebagai CLAUDE.md bila perlu)
├── README.md
├── .env.example             # daftar variabel tanpa nilai
├── .gitignore               # wajib memuat .env, data/raw/, data/interim/, *.db
├── pyproject.toml           # dependensi + konfigurasi ruff, pytest
├── docs/
│   ├── PRD.md               # ekspor dari Claude Docs
│   ├── DALANG_ERD.md
│   ├── DALANG_SCHEMA.md
│   └── DALANG_UIUX_MATERIAL3.md
├── sql/
│   ├── schema.sql
│   ├── views.sql
│   └── validation.sql
├── configs/
│   ├── prompts.yaml         # matriks prompt (topik × stance × persona × gaya × panjang)
│   ├── models.yaml          # daftar model + parameter pembangkitan
│   └── train/*.yaml         # konfigurasi tiap run
├── src/dalang/
│   ├── anon.py              # hashing ID dengan salt
│   ├── db.py                # koneksi SQLite/DuckDB
│   ├── ingest/              # D1 (NodeXL/Brand24), D3 (TOPENG), D4 (dataset publik)
│   ├── generate/            # klien API per model + generator D2, D6, D7
│   ├── perturb/             # truncate, paraphrase, typo, slang
│   ├── train/               # tahap 1, tahap 2, baseline
│   ├── evaluate/            # metrik per bin, bootstrap CI, kalibrasi, open-set
│   ├── analysis/            # framing, emosi, jaringan
│   └── app/                 # Streamlit (modul TOPENG)
├── notebooks/               # eksplorasi saja; hasil final wajib lewat src/
├── tests/
├── data/                    # TIDAK di-commit
│   ├── raw/  interim/  processed/
└── outputs/
    ├── figures/             # PNG 300 dpi, nama file memuat run_id
    └── tables/              # CSV untuk naskah, nama file memuat run_id
```

---

## 3. Standar kode

| Aspek | Aturan |
|---|---|
| Bahasa | Python 3.11 |
| Format & lint | `ruff format` + `ruff check` wajib bersih sebelum commit |
| Type hints | Wajib di semua fungsi publik di `src/` |
| Penamaan | `snake_case` untuk fungsi/variabel, `PascalCase` untuk kelas, nama kolom mengikuti `DALANG_SCHEMA.md` persis |
| Docstring | Bahasa Inggris singkat, format Google style |
| Komentar | Boleh bahasa Indonesia, jelaskan *kenapa*, bukan *apa* |
| Konfigurasi | Semua parameter di YAML `configs/`; tidak ada angka ajaib di kode |
| Path | Pakai `pathlib`; tidak ada path absolut milik satu komputer |
| Logging | Modul `logging`, bukan `print`; log tidak boleh memuat teks tweet asli atau ID mentah |
| Ketergantungan baru | Tambah ke `pyproject.toml` + alasan singkat di pesan commit |
| Notebook | Hanya eksplorasi. Angka yang masuk naskah wajib dihasilkan ulang lewat skrip di `src/` |

---

## 4. Aturan data

### 4.1 Privasi (UU PDP)
- Hash semua ID asli lewat `dalang.anon.anon()`; salt dari `DALANG_SALT` di `.env`.
- Ganti mention dan URL di teks dengan `[USER]` dan `[URL]` saat ingest.
- Data D1 disimpan di folder lokal dan repo HuggingFace **private**.
- Kutipan tweet di naskah dan UI publik **diparafrase**, bukan teks asli.

### 4.2 Integritas dataset
- Setiap perubahan data = `dataset_version` baru. Versi yang sudah dipakai `runs` tidak boleh diubah.
- Sebelum membekukan versi, jalankan `sql/validation.sql`; keenam query wajib mengembalikan 0 baris.
- `split` ditetapkan per `account_id`, dengan seed tetap, dan disimpan di tabel `accounts`.
- Tweet dari model `in_training = false` hanya boleh muncul di set open-set D7.
- `length_bin` dihitung otomatis dari `n_words`; tidak diisi manual.

### 4.3 Kode dataset
`D1` korpus MBG · `D2` sintetis · `D3` bot klasik · `D4` manusia pra-Nov 2022 · `D5` sampel emas · `D6` ketahanan · `D7` open-set

---

## 5. Aturan pembangkitan data sintetis (D2, D6, D7)

1. **API resmi langsung**, satu klien per penyedia (Anthropic, OpenAI, Google, xAI, DeepSeek). Agregator seperti OpenRouter **dilarang** untuk lima model inti karena label model bisa tidak pasti.
2. **Catat per baris:** `model_version` persis dari respons API, `prompt_id`, `variation_no`, `temperature`, `seed`, `api_request_id`, token, biaya, `finish_reason`.
3. **Prompt identik untuk semua model.** Matriks diambil dari `configs/prompts.yaml`; tidak ada prompt khusus untuk satu model.
4. **Parameter sama untuk semua model** (temperature, panjang maksimum), kecuali API tidak mendukungnya. Pengecualian dicatat di `models.yaml`.
5. **Pilot dulu:** 50 tweet per model sebelum batch penuh. Hitung biaya per tweet dan cek kualitas manual.
6. **Plafon biaya** per model di `models.yaml`; skrip berhenti otomatis jika terlampaui.
7. **Retry** dengan exponential backoff (`tenacity`), maksimal 5 kali; kegagalan dicatat, bukan diabaikan.
8. **Bangkitkan dalam rentang waktu singkat** agar versi model tidak berganti di tengah jalan. Jika versi berubah, hentikan dan catat.
9. **Hormati kebijakan penggunaan tiap penyedia.** Prompt meminta opini warganet tentang kebijakan publik, bukan instruksi kampanye menipu. Jika model menolak, catat penolakan sebagai data (`finish_reason`), jangan memaksa dengan jailbreak.
10. **Simpan offline.** Output tidak pernah dikirim ke platform media sosial mana pun.

---

## 6. Aturan eksperimen & evaluasi

1. **Setiap pelatihan atau evaluasi = satu `run`** dengan `run_id`, `dataset_version`, `git_commit`, `seed`, dan hyperparameter tercatat di tabel `runs`.
2. **Commit dulu, baru run.** Run dari working tree yang kotor tidak boleh dipakai di naskah.
3. **Data uji disegel.** Tuning hanya memakai `val`. Evaluasi akhir pada `test`, `gold_D5`, `robust_D6`, `openset_D7` dijalankan sekali per konfigurasi final.
4. **Baseline wajib:** TF-IDF + regresi logistik, detektor zero-shot (Binoculars / Fast-DetectGPT), dan replikasi metode Sun et al. Model utama harus dibandingkan dengan ketiganya.
5. **Metrik wajib:** macro-F1, akurasi, AUROC (open-set), ECE (kalibrasi), Cohen's kappa (anotasi).
6. **Laporkan per `length_bin` dan per `perturbation_type`**, bukan hanya satu angka total.
7. **Interval kepercayaan bootstrap** (minimal 1.000 resample) untuk setiap metrik di naskah.
8. **Minimal 3 seed** untuk model utama; laporkan rata-rata ± simpangan baku.
9. **Garis acak** (1/3 untuk tahap 1, 1/7 untuk tahap 2) selalu tampil di grafik pembanding.
10. **Hasil negatif tetap dilaporkan.** Jika atribusi gagal di teks pendek, itu temuan (N4), bukan sesuatu yang disembunyikan.

---

## 7. Aturan anotasi (D5)

- Minimal **dua anotator independen** per tweet; anotator tidak melihat label satu sama lain atau prediksi model.
- Panduan anotasi tertulis disepakati sebelum mulai; perubahan panduan dicatat dengan tanggal.
- Kappa dihitung dari label sebelum adjudikasi (`is_adjudicated = false`); target ≥ 0,70.
- Label final hasil diskusi disimpan sebagai baris terpisah (`is_adjudicated = true`).
- Anotasi dimulai setelah izin komisi etik penelitian keluar.

---

## 8. Aturan UI (ringkas dari `DALANG_UIUX_MATERIAL3.md`)

- Material Design 3, seed `#4B3F8F`, tema terang dan gelap.
- Hasil selalu berupa probabilitas + CI; tidak ada kata "pasti", "terbukti", atau "buzzer" untuk output model.
- Tahap 2 terlipat jika p(LLM) < 0,5; peringatan untuk teks < 11 kata.
- Setiap angka menampilkan `run_id` dan `dataset_version`.
- Tidak ada username, foto, tautan ke X, atau ekspor daftar akun di versi publik.
- Palet data dari bagian 5.2 dokumen UI; warna merah hanya untuk error sistem.

---

## 9. Aturan penulisan naskah

- Setiap angka di naskah merujuk ke file di `outputs/tables/` atau `outputs/figures/` yang namanya memuat `run_id`.
- Gunakan bahasa hati-hati: "diduga", "estimasi", "pola mirip", bukan "terbukti" atau "terdeteksi".
- Sebut model sebagai kelas atribusi gaya ("pola mirip Grok"), bukan tuduhan bahwa perusahaan terlibat.
- Bagian Etika wajib memuat: tujuan pembangkitan data sintetis, penyimpanan offline, anonimisasi, larangan identifikasi perorangan, izin etik.
- Klaim novelty N1–N5 divalidasi ulang dengan kueri Scopus/WoS (lihat PRD bagian 2) sebelum submit.
- Kode dan data sintetis dirilis bersama naskah (paket replikasi).

---

## 10. Keamanan & rahasia

`.env.example`:

```env
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
GEMINI_API_KEY=
XAI_API_KEY=
DEEPSEEK_API_KEY=
HF_TOKEN=
DALANG_SALT=
TOGETHER_API_KEY=      # opsional
X_BEARER_TOKEN=        # opsional
```

- Jika kunci API pernah ter-commit, **segera cabut (revoke) dan buat baru**; menghapus commit saja tidak cukup.
- `DALANG_SALT` tidak pernah dibagikan; kehilangan salt berarti hash tidak bisa direproduksi, jadi simpan cadangan di password manager.
- Database `.db` / `.duckdb` tidak di-commit.

---

## 11. Git

| Aspek | Aturan |
|---|---|
| Branch | `main` selalu bisa dijalankan; fitur di `feat/<nama>`, perbaikan di `fix/<nama>`, eksperimen di `exp/<run-id>` |
| Pesan commit | Conventional Commits: `feat:`, `fix:`, `data:`, `exp:`, `docs:`, `refactor:`, `test:` |
| Ukuran commit | Satu perubahan logis per commit |
| Yang tidak di-commit | `.env`, `data/raw/`, `data/interim/`, `*.db`, `*.duckdb`, checkpoint model besar (simpan di HuggingFace) |
| Tag | Setiap dataset beku dan setiap run final diberi tag (`data-v1.0`, `run-s2-0017`) |

---

## 12. Aturan khusus untuk AI coding assistant

1. Baca file ini dan `docs/` sebelum mengubah kode.
2. Jangan membuat atau mengisi angka hasil eksperimen; tulis `TBD` dan minta run dijalankan.
3. Jangan mengubah `sql/schema.sql` tanpa memperbarui `DALANG_ERD.md` dan `DALANG_SCHEMA.md` di commit yang sama.
4. Jangan menambahkan fitur yang menampilkan atau mengekspor identitas akun.
5. Jangan mengganti klien API resmi dengan agregator.
6. Jangan menjalankan pembangkitan batch penuh tanpa konfirmasi biaya dari peneliti.
7. Jangan menghapus data, run, atau versi dataset; tandai sebagai usang.
8. Tanyakan dulu bila ragu soal etika, privasi, atau validitas riset.
9. Setiap perubahan kode disertai atau diperbarui test-nya, dan `pytest` + `ruff` wajib lulus.

---

## 13. Definition of Done

Sebuah tugas dianggap selesai jika:

- [ ] `ruff check`, `ruff format --check`, dan `pytest` lulus
- [ ] Tidak ada rahasia, ID mentah, atau teks tweet asli di diff
- [ ] Dokumen terkait (`docs/`) diperbarui bila struktur data atau perilaku berubah
- [ ] Untuk perubahan data: query validasi 6/6 lolos dan `dataset_version` baru dibuat
- [ ] Untuk eksperimen: run tercatat lengkap di tabel `runs`, output memuat `run_id`
- [ ] Untuk UI: diperiksa di tema terang dan gelap, sesuai checklist dokumen UI
