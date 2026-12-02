# Tes Data & Evaluasi — DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

Versi 1.0 · 2 Desember 2026 · Pelengkap `DALANG_CICD_QA_EVALUASI.md`

> **Penting:** semua angka di dokumen ini berasal dari **data dummy** (prefiks `FAKE_`). Angka-angka ini hanya membuktikan bahwa kode evaluasi bekerja. Angka ini **bukan hasil riset** dan tidak boleh dikutip di naskah.

---

## 1. Ringkasan

Paket ini menguji pipeline evaluasi DALANG sebelum data asli tersedia. Isinya:

| File | Fungsi |
|---|---|
| `make_fixtures.py` | Membangkitkan data dummy: 300 akun, 2.050 tweet, set uji, ketahanan (D6), open-set (D7), prediksi dua run palsu, anotasi dua anotator |
| `evaluate.py` | Menghitung macro-F1 per set, per panjang teks, per gangguan, CI bootstrap, ECE, AUROC open-set, matriks kebingungan, McNemar, selisih bootstrap berpasangan, Cohen's kappa |
| `tests/test_evaluate.py` | 21 test: kebenaran metrik, aturan data, dan pipeline end-to-end |
| `fixtures/` | Data dummy hasil `make_fixtures.py` (seed `20261202`) |
| `outputs/` | `metrics.csv`, `eval_summary.json`, `report.md` dari data dummy |

**Status saat dibuat:** 21/21 test lulus; pipeline end-to-end menghasilkan laporan lengkap.

---

## 2. Cara menjalankan

```bash
pip install numpy pandas scipy scikit-learn pytest

python make_fixtures.py                     # 1. bangkitkan data dummy
python evaluate.py fixtures/predictions_fixture.csv \
                   fixtures/annotations_fixture.csv outputs/   # 2. evaluasi
pytest -q tests                             # 3. jalankan 21 test
```

Saat data asli siap, ganti `predictions_fixture.csv` dengan ekspor tabel `predictions` + label kebenaran dari view `v_stage1` / `v_stage2`, dengan kolom yang sama (bagian 3).

---

## 3. Spesifikasi data uji

### 3.1 `tweets_fixture.csv`

| Kolom | Isi | Aturan |
|---|---|---|
| `tweet_id` | `FAKE_tw_00001` | Prefiks `FAKE_` wajib untuk fixture |
| `account_id` | `FAKE_acc_0001` | Satu akun hanya di satu split |
| `split` | `train` / `val` / `test` / `field` | Ditetapkan per akun |
| `label_stage1` | `human` / `classic_bot` / `llm` | Label kebenaran tahap 1 |
| `label_model` | 6 model dikenal atau `unknown` | Kosong jika bukan LLM; `unknown` hanya di D7 |
| `n_words`, `length_bin` | Jumlah kata dan rentangnya | `length_bin` harus konsisten dengan `n_words` |
| `eval_set` | `train`, `val`, `test`, `robust_D6`, `openset_D7` | — |
| `perturbation_type` | `none`, `truncate`, `paraphrase`, `typo`, `slang` | Selain `none` hanya di D6 |
| `text_clean` | Teks dummy | Tidak boleh memuat `@` |

### 3.2 `predictions_fixture.csv`

Kolom `tweets_fixture.csv` ditambah: `run_id`, `p1_human`, `p1_classic_bot`, `p1_llm`, `pred_stage1`, `p2_<6 model>`, `pred_model`, `max_prob2`.

Data dummy dirancang agar perilakunya mirip hipotesis riset, supaya laporan bisa diperiksa masuk akal:
- Sinyal kelas benar **menguat seiring panjang teks** (meniru H2).
- Gangguan menurunkan sinyal: parafrase paling kuat, typo paling lemah.
- Run A dibuat lebih kuat dari run B.
- Tweet open-set diberi probabilitas tersebar, agar AUROC open-set bisa diuji.

### 3.3 `annotations_fixture.csv`

200 tweet dengan label dua anotator. Anotator 1 menyimpang dari label benar sekitar 10%, anotator 2 sekitar 12%.

---

## 4. Daftar test case

| ID | Kelompok | Yang diuji | Hasil yang diharapkan | Status |
|---|---|---|---|---|
| TC-01 | Metrik | Macro-F1 sama dengan scikit-learn | Selisih 0 | ✅ Lulus |
| TC-02 | Metrik | Prediksi sempurna | Macro-F1 = 1,0 | ✅ Lulus |
| TC-03 | Metrik | CI bootstrap memuat nilai titik | ci_low ≤ titik ≤ ci_high | ✅ Lulus |
| TC-04 | Metrik | ECE prediksi yakin dan benar | ECE = 0 | ✅ Lulus |
| TC-05 | Metrik | ECE prediksi yakin dan salah | ECE = 1 | ✅ Lulus |
| TC-06 | Statistik | McNemar dua model identik | p = 1 | ✅ Lulus |
| TC-07 | Statistik | McNemar model jelas lebih baik | p < 0,001 | ✅ Lulus |
| TC-08–14 | Aturan data | Batas `length_bin` (1, 10, 11, 20, 21, 40, 41) | Rentang tepat | ✅ Lulus (7 kasus) |
| TC-15 | Aturan data | `length_bin` konsisten di seluruh fixture | 100% konsisten | ✅ Lulus |
| TC-16 | Kebocoran | Satu akun di dua split | Tidak ada | ✅ Lulus |
| TC-17 | Kebocoran | Model open-set di train/val | Tidak ada | ✅ Lulus |
| TC-18 | Privasi | ID non-`FAKE_` atau `@` di teks | Tidak ada | ✅ Lulus |
| TC-19 | Label | Tweet LLM punya label model | 100% | ✅ Lulus |
| TC-20 | Label | Tweet non-LLM tanpa label model | 100% | ✅ Lulus |
| TC-21 | End-to-end | Pipeline penuh: 2 run, 4 gangguan, kappa, AUROC, ECE, laporan | Semua keluaran terbentuk dan dalam rentang valid | ✅ Lulus |

---

## 5. Contoh keluaran (DATA DUMMY)

Ringkasan dari `outputs/report.md`. Angka hanya untuk memeriksa format dan kewajaran perhitungan.

**Run A — tahap 1 per panjang teks (set `test`)**

| Panjang | n | Macro-F1 | CI 95% |
|---|---|---|---|
| Semua | 236 | 0,820 | 0,764–0,870 |
| 1–10 kata | 58 | 0,653 | 0,510–0,771 |
| 11–20 kata | 48 | 0,815 | 0,669–0,924 |
| 21–40 kata | 58 | 0,814 | 0,685–0,919 |
| > 40 kata | 72 | 0,941 | 0,882–0,988 |

**Run A — tahap 2 per gangguan (set `robust_D6`)**

| Gangguan | n | Macro-F1 |
|---|---|---|
| typo | 64 | 0,769 |
| parafrase | 64 | 0,681 |
| slang | 64 | 0,666 |
| potong (truncate) | 64 | 0,504 |

**Lainnya**
- ECE tahap 1: run A 0,103 · run B 0,087
- AUROC open-set: run A 0,928 · run B 0,830
- Run A vs run B (tahap 1): selisih macro-F1 +0,057, CI 95% −0,025 sampai 0,136; McNemar p = 0,165
- Cohen's kappa anotasi dummy: 0,733

---

## 6. Pelajaran dari uji coba ini

Uji coba dengan data dummy sudah memperlihatkan tiga hal yang penting untuk desain riset asli.

**1. Ukuran set uji per rentang panjang harus besar.**
Di data dummy, tahap 2 per rentang panjang hanya punya 10–22 tweet, sehingga lebar CI mencapai 0,3–0,5. Dengan CI selebar itu, klaim N4 (kurva memudarnya sidik jari) tidak bisa dibuktikan.

Perkiraan kebutuhan: agar setengah lebar CI akurasi ≤ 0,05 pada kondisi terburuk (p = 0,5), dibutuhkan sekitar 1,96² × 0,25 / 0,05² ≈ **385 tweet per rentang panjang** di set uji tahap 2.

| Skenario D2 | Tweet LLM di set uji (15%) | Per rentang panjang (÷ 4) | Cukup? |
|---|---|---|---|
| 3.240 tweet × 6 model = 19.440 | ≈ 2.916 | ≈ 729 | ✅ Ya |
| 1.000 tweet × 6 model = 6.000 | ≈ 900 | ≈ 225 | ❌ Kurang |

Kesimpulannya: target D2 sekitar 3.240 tweet per model di PRD sudah memadai, asalkan distribusi panjangnya merata di keempat rentang. Matriks prompt harus menjamin hal ini.

**2. Selisih dua model bisa tidak signifikan walau kelihatan besar.**
Run A unggul 0,057 macro-F1, tetapi CI selisihnya memuat 0 dan p McNemar = 0,165. Ini contoh mengapa naskah wajib melaporkan uji statistik, bukan hanya membandingkan angka titik.

**3. Akurasi dan kalibrasi bisa berlawanan.**
Run A lebih akurat, tetapi ECE-nya lebih buruk (0,103 vs 0,087, di atas ambang 0,05). Di UI, run seperti ini memicu banner kalibrasi buruk. Di riset asli, model terbaik perlu dikalibrasi (misalnya temperature scaling pada set `val`) sebelum probabilitasnya ditampilkan.

---

## 7. Integrasi ke repo DALANG

| File di paket ini | Tujuan di repo |
|---|---|
| `evaluate.py` | `src/dalang/evaluate/core.py` (dipecah per fungsi) |
| `make_fixtures.py` | `tests/fixtures/make_fixtures.py` |
| `fixtures/*.csv` | `tests/fixtures/` |
| `tests/test_evaluate.py` | `tests/test_evaluate.py` |

Setelah dipindah, test ini otomatis berjalan di workflow `ci.yml` (gate unit test dan coverage).

**Langkah berikutnya**
1. Tambahkan test untuk temperature scaling dan diagram reliabilitas.
2. Tambahkan uji tren akurasi terhadap panjang teks (regresi logistik) untuk H2.
3. Saat pilot D2 (50 tweet per model) selesai, jalankan pipeline ini pada data pilot sebagai uji asap pertama dengan data asli.
