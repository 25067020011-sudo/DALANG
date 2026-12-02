# Perbandingan State-of-the-Art (SOTA) — DALANG

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

Versi 1.0 · 2 Desember 2026 · Pelengkap PRD bagian 2 (Validasi novelty)

---

## 1. Ringkasan

DALANG berada di persimpangan empat bidang riset. Di setiap bidang, SOTA sudah mencapai angka sangat tinggi, **tetapi hampir selalu pada teks bahasa Inggris yang panjang (≥ 90 kata), dengan model yang sudah dilihat saat latih.** Ketika teks memendek, model berganti versi, atau bahasanya bukan Inggris, kinerjanya turun tajam.

| Bidang | SOTA terbaik yang ditemukan | Angka puncak | Kondisi angka itu dicapai | Celah yang diisi DALANG |
|---|---|---|---|---|
| A. Deteksi teks LLM (biner) | Binoculars, Fast-DetectGPT, DeTeCtive, Genaios (SemEval-2024) | AUROC ≈ 0,99; akurasi 96,88% | Inggris, teks panjang, generator dikenal | Tweet pendek berbahasa Indonesia |
| B. Atribusi model (LLM mana) | ATLAS (2026), Idiosyncrasies (2025), AISPACE (SemEval-2024) | 97,1–99,7% | Inggris, 90–220 kata, versi model sama | Tweet pendek, Grok & DeepSeek, open-set, bahasa Indonesia |
| C. Deteksi bot sosial | BotMoE, detektor berbasis LLM (Feng et al. 2024) | Peningkatan beberapa persen di atas SOTA sebelumnya pada TwiBot-22 | Benchmark Inggris; biner bot vs manusia | Tiga kelas: manusia, bot klasik, LLM |
| D. Teks AI berbahasa Indonesia | IndoBERT/IndoBERTweet yang di-fine-tune | Biner ChatGPT vs manusia | Teks akademik/berita, satu generator | Medsos, multi-generator, konteks politik |

**Implikasi utama:** DALANG tidak boleh menargetkan "mengalahkan 97%". Kontribusinya adalah **mengukur seberapa jauh SOTA bertahan** di kondisi nyata (tweet pendek, bahasa Indonesia, model baru), lalu memberi metode yang lebih tahan di kondisi itu.

---

## 2. Bidang A — Deteksi teks buatan LLM (biner: manusia vs AI)

| Metode | Tahun / venue | Pendekatan | Hasil utama | Keterbatasan relevan untuk DALANG |
|---|---|---|---|---|
| [Binoculars](https://arxiv.org/abs/2401.12070) | 2024 | Zero-shot; membandingkan skor dua LLM yang mirip | Mendeteksi > 90% teks ChatGPT dan LLM lain pada false positive rate 0,01%, tanpa data latih ChatGPT | Dievaluasi pada berita, tulisan kreatif, esai; pada benchmark DetectRL AUROC untuk teks Claude hanya 0,552 ([kNNProxy, 2026](https://arxiv.org/pdf/2604.02008)) |
| [Fast-DetectGPT](https://arxiv.org/abs/2310.05130) | ICLR 2024 | Zero-shot; *conditional probability curvature* | AUROC ≈ 0,99 pada tiga dataset; 340× lebih cepat dari DetectGPT | Butuh model bahasa sebagai surrogate; belum diuji pada tweet Indonesia |
| [DeTeCtive](https://arxiv.org/abs/2410.20964) | NeurIPS 2024 | Supervised; *multi-level contrastive learning* yang memperlakukan tiap LLM sebagai "penulis" dengan gaya khas | SOTA di beberapa benchmark; unggul besar pada evaluasi OOD zero-shot | Teks panjang bahasa Inggris |
| [Genaios — SemEval-2024 Task 8, Subtask A](https://arxiv.org/abs/2404.14183) | SemEval 2024 | Fitur probabilitas token (log-prob, entropi) dari empat LLaMA-2 + Transformer encoder | Akurasi 96,88% (juara monolingual Inggris) | Bahasa Inggris; domain umum |

**Temuan robustness yang penting**
- Benchmark [RAID](https://arxiv.org/abs/2405.07940) (ACL 2024; 6 juta+ teks, 11 generator, 11 serangan adversarial) menunjukkan detektor sulit menggeneralisasi ke model dan domain yang tidak dilihat; perubahan sederhana seperti strategi sampling atau *repetition penalty* sudah menjatuhkan kinerja.
- Sebaliknya, ketika semua domain dan model sudah dilihat saat latih, peserta [GenAI Detection Task 3](https://arxiv.org/html/2501.08913v1) mencapai akurasi > 99% pada FPR 5%. Artinya **angka tinggi sangat bergantung pada kesamaan data latih dan data uji**.

---

## 3. Bidang B — Atribusi model (teks ini buatan LLM yang mana?)

Inilah bidang paling dekat dengan klaim N2 dan N3 DALANG.

| Metode | Tahun / venue | Kelas | Data | Hasil utama | Keterbatasan relevan |
|---|---|---|---|---|---|
| [ATLAS](https://arxiv.org/abs/2610.19583) (KAIST) | Preprint 2026 | Keluarga GPT, Claude, Gemini, Mistral, Llama | MAABench: 6 domain bahasa Inggris, teks 90–220 kata | 99,72% in-distribution; 84,30% saat versi model bergeser (vs Idiosyncrasies 71,98%); 74,27% saat domain + versi bergeser | Tidak menguji teks pendek atau media sosial; tanpa Grok dan DeepSeek |
| [Idiosyncrasies in LLMs](https://arxiv.org/abs/2502.12150) (Sun et al., CMU) | 2025 | ChatGPT, Claude, Grok, Gemini, DeepSeek | Jawaban chat UltraChat, bahasa Inggris | 97,1% untuk 5 kelas; pembeda berakar pada distribusi kata | Teks panjang; turun tajam saat versi model berganti (lihat baris ATLAS) |
| [AISPACE — SemEval-2024 Task 8, Subtask B](https://arxiv.org/abs/2404.14183) | SemEval 2024 | Manusia + 5 generator lama (keluarga GPT-3/3.5/4, Cohere, dll.) | M4, bahasa Inggris | Akurasi 90,85% (baseline 74,61%); ensemble RoBERTa, DeBERTa, XLNet, Longformer, T5 | Generator generasi lama; bahasa Inggris |

**Catatan penting:** ATLAS membandingkan diri dengan sembilan baseline, termasuk Fast-DetectGPT, Binoculars, DeTeCtive, DA-MTL, dan Idiosyncrasies. Ini memberi daftar baseline atribusi yang diakui komunitas untuk naskah DALANG.

---

## 4. Bidang C — Deteksi bot sosial

| Metode / studi | Tahun / venue | Pendekatan | Hasil utama | Keterbatasan relevan |
|---|---|---|---|---|
| [TwiBot-22](https://arxiv.org/abs/2206.04564) | NeurIPS 2022 (Datasets) | Benchmark berbasis graf; 35 baseline diimplementasi ulang | Metode SOTA umumnya memanfaatkan struktur graf jaringan Twitter | Biner bot vs manusia; dibangun sebelum era bot LLM |
| [BotMoE](https://arxiv.org/abs/2304.06280) | 2023 | Mixture-of-Experts per modalitas (metadata, teks, graf) + sadar komunitas | Di TwiBot-22, akurasi +2,0% di atas SOTA sebelumnya (RGT) | Biner; tidak membedakan bot klasik dan bot LLM |
| [Feng et al. — "What Does the Bot Say?"](https://arxiv.org/abs/2402.00371) | ACL 2024 | Detektor berbasis LLM (mixture of heterogeneous experts) | Bot yang dimanipulasi LLM menurunkan detektor lama hingga 29,6%; detektor berbasis LLM unggul 9% di atas SOTA dan hanya turun 2,3% pada bot yang dimanipulasi ([UW News](https://www.washington.edu/news/2024/08/28/large-language-models-social-media-bots-twitter-ai/)) | Biner; bahasa Inggris |
| [Yang & Menczer — botnet fox8](https://arxiv.org/abs/2307.16336) | 2023 | Studi kasus 1.140 akun botnet ChatGPT | Akun terdeteksi lewat pola koordinasi; classifier konten LLM SOTA **gagal** membedakan akun AI dari manusia di lapangan | Satu kasus; tanpa atribusi model |
| [Trokhymovych et al.](https://arxiv.org/abs/2606.07219) | Preprint 2026 | Klasifikasi konten dengan data adversarial realistis | Data adversarial yang sadar konteks meningkatkan deteksi bot AI di dunia nyata (OOD) | 17 bahasa tanpa Indonesia; Reddit & Telegram; biner |

**Pelajaran untuk DALANG:** temuan fox8 dan Feng et al. menunjukkan bahwa **teks saja tidak cukup** untuk mendeteksi akun LLM di lapangan; pola koordinasi dan jaringan tetap penting. Ini mendukung desain DALANG yang menggabungkan heuristik TOPENG (koordinasi) dengan classifier teks.

---

## 5. Bidang D — Bahasa Indonesia

| Sumber | Tahun / venue | Isi | Relevansi |
|---|---|---|---|
| [IndoBERTweet](https://arxiv.org/abs/2109.04607) | EMNLP 2021 | Model bahasa untuk tweet Indonesia; dilatih pada 409 juta token tweet (Des 2019–Des 2020) | Backbone utama DALANG; data latihnya sebelum ChatGPT, jadi tidak "terkontaminasi" teks LLM |
| [M4](https://arxiv.org/abs/2305.14902) | EACL 2024 | Benchmark multi-generator, multi-domain, multi-bahasa termasuk Indonesia | Satu-satunya benchmark besar yang memuat bahasa Indonesia; bukan tweet |
| [M4GT-Bench](https://arxiv.org/abs/2402.11175) | 2024 | Uji transfer lintas bahasa | F1 bahasa Indonesia < 50 saat dilatih dari bahasa lain → detektor khusus Indonesia diperlukan |
| [Hakim & Yuniarti, INTEC](https://journal.unm.ac.id/index.php/INTEC/article/view/14451) | 2025 | Fine-tune IndoBERT untuk deteksi teks ChatGPT berbahasa Indonesia (M4 Indonesia, 5.774 sampel) | Biner, satu generator, konteks akademik |

---

## 6. Bukti bahwa teks pendek melemahkan deteksi (dasar klaim N4)

| Studi | Temuan |
|---|---|
| [M4](https://arxiv.org/pdf/2305.14902) | Saat panjang teks turun dari 1.000 ke 125 karakter, F1 untuk teks mesin menurun di semua subset |
| [LLM-Detector (teks Mandarin)](https://arxiv.org/pdf/2402.01158) | Akurasi Fast-DetectGPT baru naik ke 94,3% setelah teks > 100 karakter; RoBERTa baru mencapai 83,8% setelah > 200 karakter |
| [DetectRL](https://arxiv.org/pdf/2410.23746) | Ada "rentang panjang emas" 60–80 kata untuk pelatihan; detektor zero-shot lebih baik pada teks uji yang lebih panjang |
| [SMLT-MUGC](https://arxiv.org/abs/2407.12815) | Kinerja turun pada teks yang diparafrase, terutama teks pendek seperti tweet |
| [Factors Influencing Detectability](https://arxiv.org/pdf/2406.15583) | Untuk unggahan medsos yang pendek, deteksi bisa ditingkatkan dengan menggabungkan beberapa unggahan dari penulis yang sama |

Temuan terakhir langsung relevan: DALANG sebaiknya melaporkan hasil di **dua tingkat**, yaitu per tweet dan per akun (agregasi beberapa tweet), dan membandingkan keduanya.

---

## 7. Posisi DALANG terhadap SOTA

| Dimensi | Binoculars / Fast-DetectGPT | DeTeCtive | SemEval-24 B | Idiosyncrasies | ATLAS | BotMoE / Feng 2024 | IndoBERT (INTEC) | **DALANG** |
|---|---|---|---|---|---|---|---|---|
| Bahasa Indonesia | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ | ✓ |
| Tweet / teks pendek | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ (profil + tweet) | ✗ | ✓ |
| Tiga kelas (manusia / bot klasik / LLM) | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ |
| Atribusi model | ✗ | sebagian | ✓ | ✓ | ✓ | ✗ | ✗ | ✓ |
| Grok & DeepSeek | ✗ | ✗ | ✗ | ✓ | ✗ | ✗ | ✗ | ✓ |
| Open-set (model tak dikenal) | sebagian (zero-shot) | ✓ (OOD) | ✗ | ✗ | ✓ | ✗ | ✗ | ✓ |
| Kurva per panjang teks | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ |
| Wacana politik nyata | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✓ |
| Analisis komunikasi (framing, emosi, jaringan) | ✗ | ✗ | ✗ | ✗ | ✗ | sebagian (jaringan) | ✗ | ✓ |

Tanda ✓/✗ berdasarkan cakupan yang dilaporkan di makalah masing-masing, bukan pengujian ulang.

---

## 8. Implikasi untuk desain eksperimen

### 8.1 Baseline yang perlu ditambahkan
Daftar baseline di `RULES.md` dan `DALANG_CICD_QA_EVALUASI.md` perlu diperluas agar sejajar dengan SOTA:

| Peran | Baseline | Alasan |
|---|---|---|
| Deteksi biner zero-shot | Binoculars, Fast-DetectGPT | Standar zero-shot; sudah ada |
| Deteksi supervised SOTA | **DeTeCtive** | Kode publik; memperlakukan tiap LLM sebagai gaya penulis, cocok untuk tahap 1 dan 2 |
| Atribusi | Idiosyncrasies (Sun et al.) | Lima model inti sama dengan DALANG; sudah ada |
| Atribusi berbasis likelihood | **ATLAS** (jika sumber daya cukup) | SOTA terbaru untuk pergeseran versi; butuh LLM 7B per keluarga model, jadi mungkin hanya sebagian |
| Deteksi bot tingkat akun | **BotMoE** atau BotRGCN (dari kerangka TwiBot-22) | Pembanding untuk tingkat akun, bukan hanya tingkat tweet |

### 8.2 Metrik yang sebanding dengan literatur
- Laporkan **AUROC** dan **TPR pada FPR 1%** untuk tahap 1, agar sebanding dengan Binoculars dan RAID.
- Laporkan **akurasi dan macro-F1** untuk tahap 2, agar sebanding dengan SemEval dan ATLAS.
- Tambahkan uji **pergeseran versi model**: latih pada versi lama, uji pada versi baru (mengikuti protokol ATLAS). Ini memperkuat klaim N3.

### 8.3 Ekspektasi angka yang realistis
- Jangan mengharapkan 97–99% untuk tahap 2 pada tweet pendek. Literatur di bagian 6 menunjukkan penurunan tajam di bawah ~100 karakter.
- Angka yang jauh lebih rendah dari SOTA bahasa Inggris **bukan kegagalan**, asalkan dilaporkan sebagai kurva per panjang teks dengan CI. Itulah kontribusi N4.
- Jika akurasi per tweet rendah, agregasi per akun (bagian 6) menjadi jalan keluar yang didukung literatur.

### 8.4 Kalimat posisi untuk naskah (draf)
> Prior work attributes LLM-generated text with up to 97–99% accuracy, but only for English passages of 90–220 words and for model versions seen during training. Whether these fingerprints survive in short, informal, non-English social media posts — the setting in which computational propaganda actually operates — remains untested. DALANG addresses this gap for Indonesian political discourse on X.

---

## 9. Sumber

Semua tautan di tabel mengarah ke makalah asli (arXiv, ACL Anthology, NeurIPS, atau jurnal). Angka diambil dari abstrak atau hasil utama makalah tersebut, diperiksa 2 Desember 2026. Sebelum dikutip di naskah, cek ulang angka di versi final makalah (beberapa masih preprint: ATLAS, Trokhymovych et al., kNNProxy).
