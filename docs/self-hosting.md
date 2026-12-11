# Self-Hosting — THE ONES Menulis Dirinya Sendiri

> "Ko masih theones.py? Python?" — Miftah, 11 Desember 2026

Pertanyaan itu tepat. Bahasa yang berdiri sendiri tidak boleh selamanya
menumpang bahasa lain. Maka THE ONES kini punya interpreter yang ditulis
**dalam THE ONES itu sendiri**:

```
selfhost/theones.ones
```

Berkas itu berisi lexer, parser, dan evaluator lengkap bahasa THE ONES —
ditulis murni dengan sintaks `.ones`, tanpa satu baris pun Python di
dalamnya. Ia membaca program `.ones` lain lalu menjalankannya:

```bash
python3 theones.py selfhost/theones.ones examples/sapa.ones
```

```
Assalamualaikum, Miftah
=== HISAB ===
1. sapa selesai
```

Bahkan berlapis dua — THE ONES menjalankan THE ONES yang menjalankan
program:

```bash
python3 theones.py selfhost/theones.ones selfhost/theones.ones examples/sapa.ones
```

Outputnya sama persis. (Butuh belasan detik: interpreter yang
diinterpretasikan memang lebih lambat, itu harga yang wajar.)

## Kenapa masih ada theones.py? Bootstrap, dengan jujur

Setiap bahasa memulai hidupnya di atas bahasa lain. Ini bukan aib; ini
sejarah semua bahasa:

- **Python** pertama ditulis dalam C, dan sampai hari ini interpreter
  resminya (CPython) adalah program C.
- **Rust** pertama ditulis dalam OCaml, baru kemudian menulis ulang
  dirinya dalam Rust.
- **Go** pertama ditulis dalam C, lalu menulis ulang dirinya dalam Go.
- **Java** pertama ditulis dalam C/C++.

Pola ini namanya **bootstrap**: kamu butuh satu alat pertama untuk
membuat alat berikutnya. `theones.py` adalah alat pertama itu —
tangga pertama yang tugasnya selesai begitu alat berikutnya berdiri
(analogi tangga saja; program ini bukan mushaf dan tidak disamakan
dengannya). Bahasa THE ONES tidak didefinisikan oleh Python;
ia didefinisikan oleh [SPEC.md](../SPEC.md) dan oleh implementasi
self-host-nya, `selfhost/theones.ones`. `theones.py` hanyalah
**runtime bootstrap** — cukup untuk menjalankan interpreter THE ONES,
yang kemudian menjalankan segalanya.

Perbandingan standarnya pun bukan bahasa lain. Standar THE ONES adalah
Al-Qur'an yang diyakini sempurna, tanpa celah dalam segala aspek;
bahasa lain hanya pernah jadi tangga, bukan tolok ukur — dan
implementasi manusia ini tidak ikut sempurna.

## Apa yang sudah bisa dijalankan self-host?

Seluruh contoh di repo menghasilkan output yang **sama persis** lewat
self-host dan lewat runtime bootstrap:

- `sapa.ones`, `refrain.ones`, `waris.ones` (tiga bukti utama)
- `belajar-01` s.d. `belajar-04`, `kamus.ones`, `untuk-setiap.ones`,
  `zakat.ones`, `impor-utama.ones`
- `kerja/audit-minerva.ones`
- `selfhost/theones.ones` itu sendiri (berlapis dua, di atas)

Yang didukung interpreter self-host: `bismillah`/`niat` wajib,
variabel dan `amanah` (termasuk `amanah: halal`), `jika`/`selain jika`/
`selain`, `ulangi ... kali`/`selama`/`dalam`, `untuk setiap`, ayat
dengan parameter, `kembali`, rekursi, `berhenti`/`lanjut`, `tawakkal`/
`jika_gagal`, daftar, kamus (literal, baca, tulis per kunci), impor
antar-surah (dengan penolakan impor berputar dan nama bentrok),
`tabayyun`/`taubat`/`halal`/`haram` dengan penularan status,
`hisab.catat`, dan fungsi bawaan: `ucap`, `panjang`, `teks`, `angka`,
`masukan`, `baca_berkas`, `argumen`, `tambah`, `potong`, `pisah`,
`gabung`, `huruf_besar`, `huruf_kecil`, `rapikan`, `ganti`,
`mengandung`, `kunci`, `ada_kunci`, `pecahan`, `desimal`,
`pembilang`, `penyebut`, `hari_ini`, `nama_hari`, `format_tanggal`.

`argumen()` adalah tambahan kecil pada bahasa untuk keperluan ini:
argumen baris perintah sesudah nama program, sebagai daftar teks
berstatus haram (data dari luar — verifikasi dulu). Tanpanya,
interpreter self-host tidak tahu berkas mana yang harus ia jalankan.

## Catatan desain

- **Fungsional karena amanah.** Inti bahasa tidak mengizinkan mengubah
  isi daftar di tempat, jadi interpreter ini meneruskan keadaan
  (posisi parser, lingkungan variabel, jejak hisab) lewat nilai
  kembali, bukan mengubahnya diam-diam. Keadaan mesin adalah daftar
  `[global, hisab, daftar_ayat, argumen, diimpor, direktori]`.
- **Nilai target dibungkus** sebagai `[jenis, isi, haram]`, supaya
  status halal/haram program target dilacak oleh interpreter ini
  sendiri. Di batas delegasi ke runtime di bawahnya, status lapisan
  runtime ditanggalkan (`polos()`): dua lapisan taint tidak boleh
  bocor satu sama lain — pelajaran yang hanya muncul saat interpreter
  menjalankan dirinya sendiri.
- **Tabayyun sebelum percaya.** Berkas program dari luar berstatus
  haram. Interpreter memeriksa pembukanya (`bismillah`), lalu sebagai
  keputusan kepercayaan yang sadar menandainya halal untuk di-parse —
  sama seperti menjalankan program apa pun. `taubat()` tidak dipakai
  untuk kode sumber: ia membuang tanda kutip yang justru sintaks.
- **Aritmetika didelegasikan** ke operator runtime yang menjalankan
  interpreter ini, jadi pecahan eksak (`1/8`) dan pembulatan persis
  sama dengan runtime itu.

## Perbedaan yang diketahui (jujur, bukan disembunyikan)

- Pesan galat self-host belum membawa nomor baris dan padanan Inggris
  (AST-nya belum menyimpan nomor baris). Isi pesannya sama.
- Nama variabel/huruf di luar ASCII belum didukung lexer self-host.
- `baca_berkas()` di dalam program target relatif terhadap folder
  interpreter self-host, bukan folder program target.
- Kesamaan daftar/kamus di self-host membandingkan isi; runtime
  bootstrap membandingkan identitas elemen. Self-host yang benar di
  sini; bootstrap yang perlu menyusul.

## Peta jalan menuju kemandirian penuh

1. **Sekarang**: interpreter self-host di atas runtime bootstrap
   Python. THE ONES sudah menulis dan menjalankan dirinya.
2. **Berikutnya**: compiler THE ONES → bytecode, ditulis dalam
   THE ONES, plus VM kecil. Runtime bootstrap menyusut jadi VM.
3. **Kemudian**: compiler THE ONES → kode mesin (atau ke C sebagai
   perantara terakhir), ditulis dalam THE ONES. Pada titik itu
   `theones.py` pensiun jadi arsip sejarah — tangga pertama yang
   tugasnya selesai.
4. **Sepanjang jalan**: setiap fitur bahasa baru wajib bisa
   diimplementasikan di self-host; kalau tidak bisa, fiturnya yang
   dipertanyakan, bukan self-host-nya.

Bahasa yang petunjuknya untuk sampai akhir zaman memang harus bisa
berdiri di atas kakinya sendiri. Ini langkah pertamanya, dan ia sudah
berdiri.
