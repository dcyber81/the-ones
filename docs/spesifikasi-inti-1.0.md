# Spesifikasi Inti THE ONES 1.0 — BEKU (stable)

**Status:** inti bahasa ini **dibekukan**. Perilaku yang tertulis di
dokumen ini adalah janji kompatibilitas: program yang sah menurut
spesifikasi ini harus tetap berjalan dengan hasil yang sama pada
semua rilis 1.x. Perubahan yang melanggar janji itu hanya boleh
terjadi pada rilis mayor berikutnya, mengikuti `docs/versi.md`.

Dokumen ini adalah ringkasan normatif dari `SPEC.md` untuk bagian
inti. Bila ada perbedaan, dokumen ini yang menang untuk perilaku
inti; `SPEC.md` tetap menjadi uraian lengkap termasuk fitur yang
belum dibekukan (kelas, jaringan, dan fitur sesudah v0.4 ditandai
**belum beku** di sana dan tidak dijamin dokumen ini).

Penggagas: Miftahul Amin (Miftah), 11 Desember 2026. Standar
pembanding bahasa ini adalah Al-Qur'an; spesifikasi ini adalah
usaha manusia menyalurkannya dan bisa keliru — yang dibekukan
adalah perilaku implementasinya, bukan klaim kesempurnaan.

## 1. Struktur program (beku)

1. Baris pertama program adalah `bismillah`. Program tanpa
   `bismillah` ditolak **sebelum** satu pernyataan pun berjalan.
2. Sesudahnya wajib ada `niat: "teks"` dengan teks tidak kosong.
   Program tanpa niat ditolak sebelum berjalan.
3. Sesudah itu satu atau lebih blok `surah Nama:`.
4. Blok ditandai indentasi spasi yang konsisten; komentar diawali
   `#`; komentar dokumentasi diawali `tafsir:`.
5. Pernyataan tingkat surah dijalankan berurutan dari atas ke
   bawah. Sesudah seluruh pernyataan tingkat surah, ayat bernama
   `utama` (bila ada) dipanggil satu kali sebagai titik masuk.
6. `impor "berkas.ones"` di dalam surah memuat berkas lain: ayatnya
   didaftarkan, pernyataan tingkat surahnya dijalankan, ayat
   `utama` modul **tidak** dipanggil. Impor berputar, impor ulang
   berkas yang sama, dan nama ayat yang bentrok adalah galat.

## 2. Tipe dan nilai (beku)

| Tipe | Literal | Catatan normatif |
|---|---|---|
| angka bulat | `42`, `-7` | presisi tak terbatas |
| angka desimal | `3.14` | hanya muncul dari literal desimal atau `desimal(x)` |
| pecahan eksak | `1/8`, `pecahan(1,40)` | selalu tereduksi; penyebut positif |
| teks | `"..."`, `'...'` | unicode; indeks mulai 0 |
| benar/salah | `benar`, `salah` | hasil perbandingan dan logika |
| daftar | `[1, 2, 3]` | boleh multi-baris; indeks mulai 0 |
| kamus | `{"k": v}` | kunci teks/angka |
| kosong | — | hasil ayat tanpa `kembali` |
| ayat | definisi `ayat` | nilai kelas-satu (closure) |

Aturan hitung yang dibekukan:

- Pembagian `/` atas bilangan bulat/pecahan menghasilkan **pecahan
  eksak**, tidak pernah desimal diam-diam: `1/8` adalah 1/8,
  `1/3 + 1/6` tepat `1/2`, `7/2` tampil `7/2`.
- Pembagian dengan nol adalah galat yang bisa ditangkap `tawakkal`.
- `//` adalah pembagian bulat ke bawah, `%` sisa yang sejalan
  dengannya.
- `+` pada teks menggabung teks; `+` pada daftar menggabung daftar;
  mencampur tipe yang tidak sejalan adalah galat, bukan konversi
  diam-diam.
- Perbandingan `==`/`!=` membandingkan isi untuk daftar/kamus.
- Prioritas operator, dari terkuat: `tidak`/negatif >
  `* / // %` > `+ -` > banding > `dan` > `atau`. `dan`/`atau`
  berhenti dini (short-circuit).

Setiap nilai membawa status **halal** (bawaan) atau **haram**
(belum terverifikasi), §6.

## 3. Ruang lingkup variabel (beku)

- Setiap ayat yang dipanggil membuat ruang lingkup baru yang
  induknya adalah ruang lingkup **tempat ayat itu didefinisikan**
  (closure leksikal), bukan tempat ia dipanggil.
- Membaca nama mencari ke rantai induk sampai tingkat surah.
  Nama yang tidak ditemukan adalah galat yang menyebut nomor
  baris dan, bila ada nama mirip, saran ejaan.
- Menetapkan nama (`x = ...`) selalu menulis di ruang lingkup
  saat ini — penetapan di dalam ayat tidak mengubah variabel luar
  bernama sama, ia membuat variabel lokal baru. **Pengecualian:**
  bila nama itu adalah `amanah` di rantai mana pun, penetapan
  adalah galat (§4).
- Parameter ayat adalah variabel lokal ayat itu.
- Variabel loop (`ulangi item dalam ...`) hidup di ruang lingkup
  yang menjalankan loop dan tetap terbaca sesudah loop selesai,
  dengan nilai terakhirnya.

## 4. Amanah (beku)

- `amanah nama = nilai` menetapkan titipan. Menetapkan ulang nama
  amanah — dari ruang lingkup mana pun — adalah galat.
  Mendeklarasikan amanah dengan nama yang sudah ada di ruang
  lingkup yang sama adalah galat.
- Amanah **membekukan isinya mendalam**: daftar/kamus bersarang di
  dalam amanah adalah salinan beku; mengubahnya lewat alias mana
  pun (`b = titipan; b[0] = x`, `b["k"] = x`, `tambah(b, ...)`)
  adalah galat. Nilai aslinya di luar amanah tidak ikut membeku.
- `amanah nama: halal = nilai` menolak nilai berstatus haram.

## 5. Kendali alur dan ayat (beku)

- `jika kondisi maka:` / `selain jika ... maka:` / `selain:`.
- `ulangi N kali:`, `ulangi selama kondisi:`,
  `ulangi item dalam koleksi:`, `untuk setiap item dalam koleksi:`
  (daftar, kunci kamus, huruf teks). `berhenti` keluar dari loop
  terdalam, `lanjut` ke putaran berikutnya.
- `ayat nama(param, ...):` mendefinisikan fungsi; `kembali nilai`
  mengembalikan nilai, tanpa `kembali` hasilnya `kosong`.
  Rekursi diperbolehkan sampai batas rekursi runtime (§8).
- Ayat adalah nilai: bisa diteruskan sebagai argumen dan
  dikembalikan; closure menangkap variabel definisinya.
- `tawakkal:` menjalankan bloknya; galat di dalamnya ditangkap
  blok `jika_gagal nama:` (pesan galat terikat ke `nama`), atau
  dilaporkan anggun bila tidak ada `jika_gagal`. Program
  **berlanjut** sesudah blok tawakkal dalam kedua kasus.
  Galat batas langkah/rekursi (§8) **tidak** ditangkap tawakkal —
  ia menghentikan program, supaya loop tak berujung di dalam
  tawakkal tidak bisa menyembunyikan dirinya.

## 6. Halal/haram (beku)

- Sumber haram: `masukan()`, `baca_berkas()`, `argumen()`, dan
  `haram(x)`. Hasilnya selalu berstatus haram.
- Status haram **menular** lewat setiap operasi dan transformasi;
  status terverifikasi tidak ikut transformasi — hasil olahan
  data terverifikasi harus diverifikasi ulang.
- Data haram tidak boleh mengalir ke: `ucap(...)`,
  `amanah nama: halal = ...`, `hisab.catat(...)`,
  `tulis_berkas(...)`. Pelanggaran adalah galat.
- `tabayyun(x)` hanya memeriksa label: `benar` bila x ada dan
  halal. Ia **tidak** membuka `taubat()`.
- Satu-satunya jalan haram → halal: `tabayyun(x, pemeriksa)`
  dengan ayat pemeriksa yang mengembalikan `benar`, lalu
  `taubat(x[, konteks])`. Konteks: `"teks"`, `"html"`, `"sql"`,
  `"shell"`; konteks tak dikenal adalah galat. Sanitasi bersifat
  spesifik konteks dan bukan pengganti parameterized query di
  lapisan tujuan.
- **Tidak ada `halal()`**: relabel satu baris dilarang bahasa.
- Bahasa menegakkan gerbangnya; kebenaran pemeriksa adalah
  tanggung jawab penulisnya.

## 7. Berkas dan hisab (beku)

- `baca_berkas`/`tulis_berkas` hanya di dalam sandbox pohon folder
  program. Jalur absolut dan jalur yang keluar pohon (termasuk
  lewat symlink) adalah galat. Pohon berkas yang diberikan
  pengguna sendiri lewat argumen baris perintah adalah izin
  eksplisit.
- `hisab.catat(teks)` menambahkan entri bertimestamp ke log
  append-only berantai hash (`hisab.log` di folder program atau
  `THEONES_HISAB_LOG`) dan daftar hisab dicetak di akhir program,
  termasuk bila program galat di tengah jalan.
- `hisab.verifikasi()` memeriksa rantai (dan tanda HMAC bila kunci
  tersedia — bagian tanda ini belum beku, lihat SPEC §16.1).
  Tanpa kunci, sifatnya tamper-evident, bukan tamper-proof.

## 8. Batas eksekusi (beku)

Runtime wajib menghentikan program yang melampaui batas dengan
galat berbahasa Indonesia yang jelas, bukan hang atau crash:

- **Batas langkah**: jumlah pernyataan yang dieksekusi dibatasi
  (bawaan 100.000.000; dapat diatur lewat
  `THEONES_BATAS_LANGKAH`, `0` = tanpa batas). Melampauinya adalah
  galat "batas langkah" yang tidak ditangkap `tawakkal`.
- **Batas rekursi ayat**: kedalaman panggilan ayat dibatasi
  (bawaan 10.000; `THEONES_BATAS_REKURSI`). Melampauinya adalah
  galat "rekursi terlalu dalam" yang tidak ditangkap `tawakkal`.
- VM bytecode mempunyai batas langkahnya sendiri (1.000.000).

## 9. Galat (beku)

Setiap galat bahasa: pesan Indonesia sederhana, nomor baris bila
diketahui, padanan Inggris singkat, dan petunjuk perbaikan bila
ada. Kode keluar proses bukan-nol. Galat tidak pernah berupa
traceback Python mentah ke pengguna.

## 10. Yang BELUM beku

Kelas/objek, `ambil_url`, tanda HMAC hisab, compiler EVM/C,
bytecode `.tbc`, dan pustaka domain (zakat/waris/hijriah) adalah
fitur yang hidup: perilakunya boleh berubah pada rilis minor
dengan catatan di CHANGELOG. Pustaka domain adalah model belajar
berdasarkan Al-Qur'an dan hadits, bukan fatwa.
