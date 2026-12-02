# Desain UI/UX — DALANG (Material Design 3)

**DALANG: Computational Propaganda 2.0 — Hierarchical Detection and Model Attribution of LLM-Driven Accounts in the Free Nutritious Meal (MBG) Debate on X**

*DALANG = Detection of AI-Led Accounts and Narrative Generators*

Versi 1.0 · 2 Desember 2026 · Turunan dari PRD, ERD, dan Schema DALANG

---

## 1. Ringkasan

DALANG adalah dashboard riset untuk melihat porsi teks buatan AI dalam perdebatan MBG di X, menguji satu tweet, dan memeriksa kinerja model. Desainnya memakai **Material Design 3 (M3)** dengan satu prinsip utama: **ketidakpastian selalu ditampilkan, tidak pernah disembunyikan.**

| Item | Keputusan |
|---|---|
| Sistem desain | Material Design 3, skema warna *tonal spot* dari satu warna seed |
| Warna seed | `#4B3F8F` (indigo malam, merujuk layar wayang saat pertunjukan) |
| Bahasa UI | Bahasa Indonesia; istilah teknis (macro-F1, AUROC) tetap dalam bahasa Inggris |
| Tema | Terang dan gelap, keduanya wajib |
| Platform | Desktop dulu (peneliti dan reviewer), tetap responsif sampai layar ponsel |
| Implementasi | Tahap riset: modul Streamlit di TOPENG. Tahap publik: React + Material Web |

---

## 2. Prinsip UX

1. **Probabilitas, bukan vonis.** Setiap hasil tampil sebagai probabilitas dengan interval kepercayaan. UI tidak pernah menulis "akun ini buzzer" atau "ini pasti Claude".
2. **Agregat, bukan perorangan.** Data lapangan (D1) hanya ditampilkan agregat. Akun tampil sebagai hash pendek, tanpa username, foto, atau tautan ke X.
3. **Panjang teks menentukan kepercayaan.** Tweet pendek diberi peringatan, karena sidik jari model memudar pada teks pendek (klaim N4).
4. **Bisa dilacak.** Setiap angka di layar menyebut `run_id` dan `dataset_version` asalnya, sehingga bisa dicocokkan dengan naskah.
5. **Ringkas dulu, rinci jika diminta.** Kartu ringkasan di atas; tabel, matriks, dan JSON mentah di panel yang bisa dibuka.
6. **Netral secara politik.** Warna tidak menyiratkan pro atau kontra MBG. Merah hanya untuk error sistem, bukan untuk stance.

---

## 3. Persona & alur utama

| Persona | Tujuan di DALANG | Layar utama |
|---|---|---|
| Peneliti (Indri dan tim) | Memantau pembangkitan data, melatih model, mengekspor tabel naskah | Generator, Evaluasi |
| Dosen pembimbing / reviewer Q1 | Memeriksa validitas: kappa, kurva panjang teks, uji open-set | Evaluasi, Metodologi |
| Pemeriksa fakta / jurnalis | Melihat porsi teks AI pada isu MBG dan menguji tweet yang mencurigakan | Ringkasan, Uji Teks |
| Regulator | Melihat temuan tingkat ekosistem | Ringkasan, Komunikasi |

**Alur 1: menguji satu tweet**
Uji Teks → tempel tweet → lihat peringatan panjang teks → hasil tahap 1 (3 kelas) → jika LLM, hasil tahap 2 (7 model) → buka "kenapa?" (kata-kata berpengaruh) → salin hasil dengan `run_id`.

**Alur 2: memeriksa validitas untuk naskah**
Evaluasi → pilih run → kurva akurasi per panjang teks → matriks kebingungan → tab ketahanan → ekspor CSV/PNG untuk naskah.

---

## 4. Arsitektur informasi & navigasi

```
DALANG
├── 1. Ringkasan            (estimasi porsi teks AI di korpus MBG)
├── 2. Uji Teks             (analisis satu tweet: tahap 1 + tahap 2)
├── 3. Akun                 (agregat skor per akun, ter-hash)
├── 4. Jaringan             (graf retweet/reply diwarnai kelas akun)
├── 5. Komunikasi           (framing, 9 emosi, sentiment per kelas)
├── 6. Evaluasi Model       (metrik, kurva panjang teks, ketahanan, open-set)
├── 7. Generator Data       (progres D2/D6/D7 per model, biaya, kualitas)
└── 8. Metodologi & Etika   (cara kerja, batasan, pernyataan etika)
```

**Navigasi per ukuran layar (window size class M3)**

| Kelas | Lebar | Navigasi | Tata letak |
|---|---|---|---|
| Compact | < 600 dp | Navigation bar bawah (5 item: Ringkasan, Uji Teks, Jaringan, Evaluasi, Lainnya) | 1 kolom, margin 16 |
| Medium | 600–839 dp | Navigation rail | 1–2 kolom, margin 24 |
| Expanded | 840–1199 dp | Navigation rail + label | 2 panel (list–detail), margin 24 |
| Large / Extra-large | ≥ 1200 dp | Navigation drawer standar (selalu terbuka) | Grid 12 kolom, maks. lebar konten 1440 |

**Top app bar** (*small*): judul halaman, pemilih `run_id`, pemilih `dataset_version`, tombol tema terang/gelap, menu bantuan.

---

## 5. Design tokens

### 5.1 Skema warna (dibangkitkan dari seed `#4B3F8F`, varian *tonal spot*)

Dibangkitkan dengan Material Color Utilities. Untuk membuat ulang atau menyesuaikan, masukkan seed yang sama ke Material Theme Builder.

| Role | Terang | Gelap |
|---|---|---|
| primary | `#60598A` | `#C9C1ED` |
| on-primary | `#FCF7FF` | `#413C60` |
| primary-container | `#CBC2FB` | `#534E73` |
| on-primary-container | `#423C6B` | `#E6DFFF` |
| secondary | `#605C72` | `#C9C3DC` |
| on-secondary | `#FCF7FF` | `#413E52` |
| secondary-container | `#E5DFF9` | `#3C394D` |
| on-secondary-container | `#534F64` | `#C2BCD5` |
| tertiary | `#785375` | `#FFE3F8` |
| on-tertiary | `#FFF7F9` | `#6F4B6C` |
| tertiary-container | `#FECEF6` | `#FECEF6` |
| on-tertiary-container | `#664263` | `#664263` |
| error | `#A8364B` | `#F97386` |
| on-error | `#FFF7F7` | `#490013` |
| error-container | `#F97386` | `#871C34` |
| on-error-container | `#6E0523` | `#FF97A3` |
| surface | `#FDF8FE` | `#0E0E12` |
| on-surface | `#33313A` | `#E8E3F0` |
| on-surface-variant | `#605E68` | `#ADA9B5` |
| surface-container-lowest | `#FFFFFF` | `#000000` |
| surface-container-low | `#F7F2FA` | `#141318` |
| surface-container | `#F1ECF6` | `#1A191F` |
| surface-container-high | `#EBE6F1` | `#201F26` |
| surface-container-highest | `#E5E0ED` | `#26252D` |
| outline | `#7C7984` | `#77747E` |
| outline-variant | `#B4B0BC` | `#494750` |
| inverse-surface | `#0E0E12` | `#FDF8FE` |
| inverse-primary | `#CBC2FB` | `#605A81` |

**Penggunaan role**
- `primary`: tombol utama (Analisis, Ekspor), indikator aktif di navigasi.
- `primary-container`: kartu yang sedang dipilih, chip filter aktif.
- `tertiary-container`: penanda temuan novelty (misalnya hasil atribusi tahap 2).
- `error`: hanya untuk kegagalan sistem (API gagal, data tidak valid). **Tidak pernah** dipakai untuk menandai kelas akun.
- Peringatan non-error (teks pendek, kalibrasi rendah) memakai `secondary-container` + ikon `warning`.

### 5.2 Palet visualisasi data

Warna data terpisah dari warna tema agar tetap terbaca di kedua tema. Kontras sudah dihitung terhadap `surface` (≥ 3:1 untuk elemen grafik non-teks, WCAG 1.4.11). Setiap warna **selalu disertai label atau pola**; warna tidak pernah menjadi satu-satunya pembeda.

**Tahap 1: kelas akun**

| Kelas | Terang | Kontras | Gelap | Kontras | Pola cadangan |
|---|---|---|---|---|---|
| Manusia | `#0072B2` | 4,95 | `#4FA3D9` | 6,95 | Isi penuh |
| Bot klasik | `#B85F00` | 4,29 | `#B85F00` | 4,29 | Garis diagonal |
| LLM | `#A8327E` | 5,85 | `#D16AAE` | 5,86 | Titik-titik |

**Tahap 2: model asal**

| Kelas model | Terang | Kontras | Gelap | Kontras |
|---|---|---|---|---|
| Claude | `#C4501B` | 4,44 | `#C4501B` | 4,14 |
| ChatGPT | `#00866A` | 4,34 | `#00866A` | 4,24 |
| Gemini | `#2F6FD6` | 4,59 | `#2F6FD6` | 4,00 |
| Grok | `#4D4D4D` | 8,06 | `#9E9E9E` | 7,19 |
| DeepSeek | `#7A5AC8` | 4,86 | `#7A5AC8` | 3,78 |
| Open-weight lain | `#8A7300` | 4,42 | `#8A7300` | 4,16 |
| Tidak dikenal | `#7C7984` | 4,07 | `#7C7984` | 4,52 |

Catatan: warna ini sengaja **bukan** warna merek perusahaan, agar tidak terkesan berafiliasi.

**Skala berurutan** (probabilitas 0 → 1): 7 tingkat dari `surface-container` ke `primary`, dipakai di heatmap dan matriks kebingungan.

### 5.3 Tipografi

| Peran | Font | Ukuran / tinggi baris | Berat | Dipakai untuk |
|---|---|---|---|---|
| Display Small | Plus Jakarta Sans | 36 / 44 | 600 | Angka KPI utama |
| Headline Small | Plus Jakarta Sans | 24 / 32 | 600 | Judul halaman |
| Title Large | Plus Jakarta Sans | 22 / 28 | 600 | Judul kartu besar |
| Title Medium | Roboto | 16 / 24 | 500 | Judul kartu, judul dialog |
| Body Large | Roboto | 16 / 24 | 400 | Teks tweet yang diuji |
| Body Medium | Roboto | 14 / 20 | 400 | Teks umum |
| Body Small | Roboto | 12 / 16 | 400 | Keterangan grafik, sumber angka |
| Label Large | Roboto | 14 / 20 | 500 | Teks tombol |
| Label Medium | Roboto | 12 / 16 | 500 | Chip, label sumbu |
| Mono | Roboto Mono | 12 / 16 | 400 | `run_id`, hash akun, versi model |

Plus Jakarta Sans (karya Tokotype, Jakarta) dipakai untuk judul agar identitas Indonesia terasa; Roboto tetap untuk isi sesuai default M3. Angka di tabel memakai *tabular figures* (`font-variant-numeric: tabular-nums`).

### 5.4 Bentuk, elevasi, jarak, gerak

| Token | Nilai | Dipakai untuk |
|---|---|---|
| Corner extra-small | 4 dp | Tooltip, chip kecil |
| Corner small | 8 dp | Chip, text field |
| Corner medium | 12 dp | Kartu |
| Corner large | 16 dp | Panel samping, sheet |
| Corner extra-large | 28 dp | Dialog |
| Corner full | 50% | Tombol, FAB, badge |
| Elevasi level 0 / 1 / 2 / 3 | 0 / 1 / 3 / 6 dp | Permukaan dasar / kartu / app bar saat scroll / dialog dan menu |
| Grid jarak | kelipatan 4 dp (8, 12, 16, 24, 32) | Semua padding dan gap |
| Durasi short | 100–200 ms | Hover, chip, switch |
| Durasi medium | 250–400 ms | Panel terbuka, transisi kartu |
| Easing | *emphasized* `cubic-bezier(0.2, 0, 0, 1)` | Transisi masuk |

Di M3, elevasi ditunjukkan terutama lewat warna `surface-container-*`, bukan bayangan tebal.

---

## 6. Komponen M3 yang dipakai

| Komponen | Tempat | Aturan |
|---|---|---|
| Navigation rail / drawer / bar | Navigasi utama | Ikon Material Symbols *Rounded*, label selalu tampil |
| Top app bar (small) | Semua halaman | Berisi pemilih run dan dataset |
| Elevated / filled card | KPI, ringkasan | Satu angka utama + interval kepercayaan + sumber |
| Outlined card | Penjelasan, catatan metodologi | Untuk konten sekunder |
| Filled button | Aksi utama: "Analisis", "Ekspor" | Maksimal satu per area |
| Outlined / text button | Aksi sekunder | — |
| Segmented button | Ganti tampilan: Tahap 1 / Tahap 2, Terang / Gelap | 2–4 opsi |
| Filter chip | Filter model, panjang teks, topik MBG, stance | Multi-pilih |
| Assist chip | Contoh tweet di layar Uji Teks | Klik untuk mengisi kolom |
| Outlined text field (multiline) | Input tweet | Penghitung kata di bawahnya |
| Linear progress (determinate) | Bar probabilitas per kelas, progres generator | Angka persen selalu di sampingnya |
| Circular progress (indeterminate) | Saat model berjalan | — |
| Banner | Peringatan etika, teks terlalu pendek | Tidak bisa ditutup untuk peringatan etika |
| Snackbar | Konfirmasi: "Hasil disalin" | Maks. 4 detik |
| Tooltip (rich) | Penjelasan istilah: macro-F1, ECE, open-set | Bahasa awam |
| Dialog | Konfirmasi pembangkitan data (biaya) | Menampilkan estimasi biaya sebelum jalan |
| Data table | Metrik, daftar akun ter-hash | Kolom bisa diurutkan, angka rata kanan |
| Side sheet | Detail akun / detail tweet | Dibuka dari tabel tanpa pindah halaman |
| Tabs (primary) | Sub-bagian Evaluasi | Ringkasan, Panjang Teks, Ketahanan, Open-set |
| Badge | Jumlah tweet yang gagal dibangkitkan | Di navigasi Generator |

---

## 7. Desain layar

Wireframe di bawah untuk lebar *expanded* (≥ 840 dp). Pada *compact*, kartu ditumpuk satu kolom dengan urutan yang sama.

### 7.1 Ringkasan

Tujuan: menjawab "berapa porsi teks buatan AI dalam perdebatan MBG?" dalam satu tatapan.

```
┌──────┬──────────────────────────────────────────────────────────────────┐
│ NAV  │ Ringkasan                  [run: s1-0042 ▾] [D1 v1.0 ▾] [☀/☾] [?] │
│      ├──────────────────────────────────────────────────────────────────┤
│ ◉    │ ⚠ Banner: Angka adalah estimasi probabilistik tingkat korpus.    │
│ Ring │   Tidak untuk menilai akun perorangan.                            │
│ ○    ├────────────────┬────────────────┬────────────────┬───────────────┤
│ Uji  │ Teks diduga LLM│ Bot klasik     │ Manusia        │ Model dominan │
│ ○    │ 18,4 %         │ 9,7 %          │ 71,9 %         │ (tahap 2)     │
│ Akun │ CI 95%: 16–21  │ CI 95%: 8–11   │ CI 95%: 69–74  │ open-weight   │
│ ○    │ dari 52.310 tw │                │                │ p = 0,41      │
│ Jar  ├────────────────┴────────────────┴────────────────┴───────────────┤
│ ○    │ Porsi kelas akun per minggu (Mar–Mei 2026)       [area bertumpuk] │
│ Kom  │ ▁▂▃▅▆▇  garis penanda: koreksi pagu, insiden SPPG                 │
│ ○    ├──────────────────────────────────┬───────────────────────────────┤
│ Eval │ Atribusi model (tweet kelas LLM) │ Porsi LLM per topik MBG       │
│ ○    │ ███████ open-weight   41%        │ anggaran   ████  24%          │
│ Gen  │ ████    ChatGPT       19%        │ keracunan  ███   17%          │
│ ○    │ ███     Gemini        14% ...    │ ...                           │
│ Meto │ [bar horizontal + CI whisker]    │ [bar horizontal]              │
│      ├──────────────────────────────────┴───────────────────────────────┤
│      │ Sumber: run s1-0042 + s2-0017 · dataset v1.0 · dibekukan 15 Jan  │
└──────┴──────────────────────────────────────────────────────────────────┘
```
*Angka di wireframe hanya contoh tata letak, bukan hasil.*

Aturan:
- Kartu KPI: angka di Display Small, CI di Body Small `on-surface-variant`, sumber di Mono.
- Grafik mingguan memakai palet tahap 1 + pola; garis penanda peristiwa memakai `outline` putus-putus dengan label.
- Kartu "Model dominan" memakai `tertiary-container` karena ini temuan novelty.

### 7.2 Uji Teks

Tujuan: menguji satu tweet dan memahami seberapa yakin hasilnya.

```
┌──────┬──────────────────────────────────────────────────────────────────┐
│ NAV  │ Uji Teks                                                          │
│      ├───────────────────────────────┬──────────────────────────────────┤
│      │ Tempel tweet                  │ Hasil                             │
│      │ ┌───────────────────────────┐ │ TAHAP 1 · Jenis penulis           │
│      │ │ MBG ini program bagus tapi│ │ LLM        ████████████░  0,82   │
│      │ │ pengawasannya harus ...   │ │ Manusia    ██░░░░░░░░░░░  0,14   │
│      │ └───────────────────────────┘ │ Bot klasik ░░░░░░░░░░░░░  0,04   │
│      │ 23 kata · rentang 21–40       │                                   │
│      │                               │ TAHAP 2 · Model asal              │
│      │ Contoh: (chip) (chip) (chip)  │ [Tahap 1 | Tahap 2] segmented     │
│      │                               │ Gemini      ███████░░  0,46      │
│      │ [  Analisis  ]  filled        │ ChatGPT     ████░░░░░  0,27      │
│      │                               │ Claude      ██░░░░░░░  0,11 ...  │
│      │ ⓘ Akurasi atribusi pada       │                                   │
│      │   rentang 21–40 kata:         │ Keyakinan: SEDANG                 │
│      │   macro-F1 0,xx (lihat Eval.) │ ▸ Kenapa? (kata berpengaruh)      │
│      │                               │ ▸ Detail teknis (JSON, run_id)    │
│      │                               │ [Salin hasil] [Laporkan keliru]   │
└──────┴───────────────────────────────┴──────────────────────────────────┘
```

Aturan:
- **Tahap 2 hanya tampil penuh jika p(LLM) ≥ 0,5.** Di bawah itu, tahap 2 dilipat dengan teks "Atribusi model tidak relevan karena teks lebih mungkin ditulis manusia."
- **Peringatan panjang teks:** jika < 11 kata, tampilkan banner `secondary-container`: "Teks sangat pendek. Pada rentang ini sidik jari model sering tidak terbaca, jadi hasil atribusi kurang dapat diandalkan."
- **Label keyakinan** (Tinggi / Sedang / Rendah) diturunkan dari probabilitas maksimum *dan* akurasi rentang panjang teks dari run aktif, tidak dari probabilitas saja.
- "Kenapa?" menampilkan teks dengan kata yang di-*highlight* (`primary-container`, intensitas sesuai bobot SHAP) + legenda.
- "Salin hasil" menyalin teks berisi probabilitas, `run_id`, dan versi model, sehingga kutipan selalu bisa dilacak.
- Teks yang diuji **tidak disimpan** kecuali pengguna mencentang "Simpan untuk evaluasi".

### 7.3 Akun

```
┌──────┬──────────────────────────────────────────────────────────────────┐
│ NAV  │ Akun (agregat, ter-hash)          [filter chip: p(LLM) ≥ 0,7 ×]   │
│      ├──────────────────────────────────────────┬───────────────────────┤
│      │ Hash       Tweet  p(Man) p(Bot) p(LLM)   │ SIDE SHEET            │
│      │ a3f9…c21    48    0,12   0,05   0,83 ▸   │ Akun a3f9…c21         │
│      │ 7be0…4d8    31    0,20   0,61   0,19 ▸   │ Distribusi p per tweet│
│      │ ...                                      │ [histogram]           │
│      │                                          │ Model dominan + CI    │
│      │ Menampilkan 1–50 dari 8.912  [‹ ›]       │ Komunitas jaringan: 4 │
│      │                                          │ Emosi dominan: marah  │
└──────┴──────────────────────────────────────────┴───────────────────────┘
```

Aturan: tidak ada username, foto, tautan ke X, atau teks tweet lengkap. Hash ditampilkan 4 + 3 karakter. Tombol ekspor daftar akun **tidak ada** di versi publik.

### 7.4 Jaringan

- Graf force-directed (retweet / reply / mention / quote dapat difilter dengan chip).
- Simpul diwarnai palet tahap 1 dan dibedakan bentuk: lingkaran = manusia, persegi = bot klasik, segitiga = LLM.
- Ukuran simpul = degree centrality. Panel kanan: komposisi kelas per komunitas Louvain/Leiden (bar bertumpuk).
- Slider jendela waktu (Maret–Mei 2026) di bawah graf.
- Alternatif tabel untuk pembaca layar: daftar komunitas dengan ukuran dan komposisi kelas.

### 7.5 Komunikasi

Menjawab RQ3: apakah akun LLM berbeda dari akun manusia?

- Tiga kartu berdampingan: **Framing**, **9 Emosi**, **Sentiment**. Masing-masing berupa grouped bar (manusia vs bot klasik vs LLM).
- Di bawah setiap grafik: hasil uji statistik dalam bahasa awam + angka teknis di tooltip. Contoh: "Akun LLM lebih jarang marah dibanding manusia (perbedaan kecil–sedang)."
- Chip filter: topik MBG, stance, jendela waktu.

### 7.6 Evaluasi Model

Tabs: **Ringkasan · Panjang Teks · Ketahanan · Open-set · Anotasi**

```
┌──────┬──────────────────────────────────────────────────────────────────┐
│ NAV  │ Evaluasi Model                     [run: s2-0017 ▾] [Ekspor ▾]   │
│      │ [Ringkasan] [Panjang Teks] [Ketahanan] [Open-set] [Anotasi]      │
│      ├──────────────────────────────────────────────────────────────────┤
│      │ Akurasi atribusi menurun pada teks pendek    [grafik garis + CI]  │
│      │ macro-F1                                                          │
│      │ 1,0 ┤                                  ●──── >40                  │
│      │     ┤                        ●─────────                           │
│      │     ┤            ●──────────                                      │
│      │     ┤  ●─────────                                                 │
│      │ 0,14┤- - - - - - - - - - - - - - - - - acak (1/7)                 │
│      │     └──1–10────11–20────21–40────>40── kata                       │
│      │ Garis per model: Claude · ChatGPT · Gemini · Grok · DeepSeek      │
│      ├───────────────────────────────┬──────────────────────────────────┤
│      │ Matriks kebingungan 7×7       │ Tabel metrik (sortable)           │
│      │ [heatmap skala berurutan]     │ eval_set · bin · metrik · CI      │
└──────┴───────────────────────────────┴──────────────────────────────────┘
```

Aturan:
- Grafik "Panjang Teks" adalah visual utama untuk klaim N4; garis acak 1/7 selalu tampil sebagai pembanding.
- Tab **Ketahanan**: small multiples per jenis gangguan (potong, parafrase, typo, slang), sumbu Y sama.
- Tab **Open-set**: kurva ROC + nilai AUROC untuk mendeteksi model tidak dikenal.
- Tab **Anotasi**: Cohen's kappa + tabel ketidaksepakatan antar-anotator.
- **Ekspor** menghasilkan PNG 300 dpi (siap naskah) dan CSV, dengan nama file berisi `run_id`.

### 7.7 Generator Data

```
┌──────┬──────────────────────────────────────────────────────────────────┐
│ NAV  │ Generator Data                          [ + Bangkitkan batch ]   │
│      ├──────────────────────────────────────────────────────────────────┤
│      │ Model      Versi (dari API)   Progres D2            Biaya  Gagal │
│      │ Claude     <versi>            ██████████░░ 2.810/3.240  $x    3  │
│      │ ChatGPT    <versi>            ████████████ 3.240/3.240  $x    0  │
│      │ Gemini     <versi>            ███████░░░░░ 1.950/3.240  $x   12  │
│      │ Grok       <versi>            ██████░░░░░░ 1.620/3.240  $x    0  │
│      │ DeepSeek   <versi>            █████░░░░░░░ 1.400/3.240  $x    1  │
│      │ Llama/Qwen lokal              ...                               │
│      ├──────────────────────────────────────────────────────────────────┤
│      │ Keseimbangan matriks prompt: 1.072/1.080 lengkap untuk 5 model   │
│      │ Validasi integritas: 6/6 lolos ✓       [Bekukan dataset v1.0]    │
└──────┴──────────────────────────────────────────────────────────────────┘
```

Aturan:
- Klik "Bangkitkan batch" membuka **dialog** yang menampilkan jumlah prompt, model, dan estimasi biaya sebelum dijalankan.
- Kolom "Versi" menampilkan `model_version` persis dari API (Mono). Jika versi berubah di tengah pembangkitan, tampil banner peringatan.
- Tombol "Bekukan dataset" aktif hanya jika keenam query validasi integritas lolos.
- Layar ini hanya untuk peran peneliti; tidak ada di versi publik.

### 7.8 Metodologi & Etika

Halaman baca berisi: cara kerja dua tahap (diagram), sumber data D1–D7, batasan (teks pendek, model yang di-fine-tune, label lapangan tidak pasti), pernyataan etika, dan kontak peneliti. Banner etika di layar lain menautkan ke halaman ini.

---

## 8. Pola UX penting

### 8.1 Menampilkan ketidakpastian

| Situasi | Tampilan |
|---|---|
| Probabilitas satu tweet | Bar + angka 2 desimal; tidak ada label "pasti" |
| Estimasi korpus | Angka + CI 95% di bawahnya, whisker di grafik |
| Keyakinan rendah | Chip `Keyakinan: Rendah` + alasan ("teks 7 kata", "probabilitas tersebar") |
| Kalibrasi run buruk (ECE > 0,05) | Banner di atas semua hasil run tersebut |

### 8.2 Pagar etika di UI

- Banner etika permanen di Ringkasan, Akun, dan Jaringan.
- Tidak ada fitur cari berdasarkan username.
- Tidak ada ekspor daftar akun di versi publik.
- Kutipan tweet di layar publik diparafrase, bukan teks asli.
- Tombol "Laporkan keliru" di Uji Teks untuk umpan balik salah deteksi.

### 8.3 Status kosong, memuat, dan error

| Status | Contoh teks |
|---|---|
| Kosong (Uji Teks) | "Tempel satu tweet berbahasa Indonesia untuk mulai. Hasil paling andal untuk teks di atas 20 kata." |
| Memuat | Circular progress + "Menjalankan tahap 1…" lalu "Menjalankan tahap 2…" |
| Error API | Banner `error-container`: "Model tidak dapat dijalankan. Coba lagi, atau pilih run lain." + tombol Coba lagi |
| Bahasa lain | "Teks ini tampaknya bukan bahasa Indonesia. Model hanya dilatih pada tweet Indonesia." |
| Belum ada data | "Belum ada run evaluasi untuk dataset ini. Jalankan pelatihan dulu di pipeline." |

### 8.4 Pedoman microcopy

- Gunakan "diduga", "kemungkinan", "estimasi"; hindari "terbukti", "pasti", "terdeteksi sebagai buzzer".
- Sebut "akun berbasis LLM", bukan "akun palsu".
- Sebut nama model sebagai kelas atribusi ("pola mirip Gemini"), bukan tuduhan bahwa perusahaan terlibat.

---

## 9. Aksesibilitas

| Kriteria | Penerapan |
|---|---|
| Kontras teks | ≥ 4,5:1 (teks biasa), ≥ 3:1 (teks besar); role M3 di atas sudah memenuhi pasangan `on-*` |
| Kontras grafik | ≥ 3:1 untuk elemen non-teks; palet data sudah diuji (bagian 5.2) |
| Tidak bergantung warna | Pola, bentuk simpul, dan label langsung di grafik |
| Target sentuh | Minimal 48 × 48 dp |
| Keyboard | Semua aksi bisa dengan Tab/Enter; fokus terlihat (outline 2 dp `primary`) |
| Pembaca layar | Setiap grafik punya `aria-label` berisi temuan + tabel alternatif tersembunyi |
| Gerak | Hormati `prefers-reduced-motion`: animasi graf jaringan dimatikan |
| Ukuran teks | Tata letak tetap utuh sampai zoom 200% |

---

## 10. Implementasi

### 10.1 Tahap riset: Streamlit (modul TOPENG)

`.streamlit/config.toml`:

```toml
[theme]
base = "light"
primaryColor = "#60598A"
backgroundColor = "#FDF8FE"
secondaryBackgroundColor = "#F1ECF6"
textColor = "#33313A"
font = "sans serif"
```

Token tambahan lewat CSS (`st.markdown("<style>…</style>", unsafe_allow_html=True)`):

```css
:root {
  --md-sys-color-primary: #60598A;
  --md-sys-color-primary-container: #CBC2FB;
  --md-sys-color-tertiary-container: #FECEF6;
  --md-sys-color-surface-container: #F1ECF6;
  --md-sys-color-outline-variant: #B4B0BC;
  --md-sys-shape-corner-medium: 12px;
  --dalang-human: #0072B2;
  --dalang-classic-bot: #B85F00;
  --dalang-llm: #A8327E;
}
div[data-testid="stMetric"] {
  background: var(--md-sys-color-surface-container);
  border-radius: var(--md-sys-shape-corner-medium);
  padding: 16px;
}
```

Pemetaan komponen: `st.metric` → kartu KPI · `st.tabs` → primary tabs · `st.segmented_control` → segmented button · `st.pills` / `st.multiselect` → filter chip · `st.progress` → linear progress · `st.warning` / `st.info` → banner · `st.toast` → snackbar · `st.dialog` → dialog · `st.dataframe` → data table · Plotly dengan palet bagian 5.2 untuk semua grafik.

### 10.2 Tahap publik: React + Material Web

- Komponen: `@material/web` (komponen resmi Material 3 untuk web) atau MUI dengan token M3.
- Token: ekspor dari Material Theme Builder (seed `#4B3F8F`) sebagai CSS custom properties `--md-sys-color-*`, `--md-sys-typescale-*`.
- Grafik: Plotly.js atau Vega-Lite dengan palet data bagian 5.2.
- Graf jaringan: Sigma.js (WebGL) untuk ribuan simpul.
- Ikon: Material Symbols Rounded.
- Font: Plus Jakarta Sans + Roboto + Roboto Mono via Google Fonts.

---

## 11. Checklist sebelum rilis

- [ ] Kedua tema (terang dan gelap) diperiksa di semua layar
- [ ] Semua grafik punya label langsung, pola, dan tabel alternatif
- [ ] Tidak ada username, foto, atau tautan X di mana pun
- [ ] Setiap angka menampilkan `run_id` dan `dataset_version`
- [ ] Peringatan teks pendek muncul untuk < 11 kata
- [ ] Tahap 2 terlipat jika p(LLM) < 0,5
- [ ] Ekspor PNG 300 dpi dan CSV berfungsi di layar Evaluasi
- [ ] Uji keyboard dan pembaca layar (NVDA / VoiceOver)
- [ ] Layar Generator dan ekspor akun tersembunyi di versi publik
- [ ] Microcopy diperiksa: tidak ada kata "pasti", "terbukti", "buzzer" untuk hasil model
