# THE ONES — Bahasa Pemrograman Al-Qur'an

![versi](https://img.shields.io/badge/versi-0.4.0-green)
![lisensi](https://img.shields.io/badge/lisensi-MIT-blue)
![python](https://img.shields.io/badge/python-3%20stdlib-yellow)
![tes](https://img.shields.io/badge/tes-run__tests.py-brightgreen)

**Penggagas: Miftahul Amin (Miftah)** — 11 Desember 2026.

> Al-Qur'an adalah petunjuk bagi umat manusia sampai akhir zaman.
> Maka di dalam pemrograman pun ia harusnya bisa diaplikasikan.

THE ONES adalah bahasa pemrograman yang dibangun dari prinsip-prinsip
Al-Qur'an. Bukan tempelan istilah pada bahasa yang sudah ada — aturan
bahasanya sendiri lahir dari konsep Qur'ani:

- **Program tanpa `niat` tidak boleh berjalan.** Niat dinyatakan sebelum amal.
- **Setiap program dibuka `bismillah`.**
- **`tabayyun(x, pemeriksa)` adalah fungsi bawaan** — verifikasi sebelum
  percaya (Al-Hujurat: 6), dengan ayat pemeriksa yang menyatakan benar.
- **Data berstatus `halal`/`haram`.** Data belum terverifikasi tidak bisa
  mengalir ke layar, titipan, berkas, atau catatan. Tidak ada relabel
  satu baris (`halal()` dihapus): satu-satunya jalan adalah
  `tabayyun(x, pemeriksa)` lalu `taubat(x, konteks)`.
- **`amanah` beku mendalam** — titipan tidak bisa diubah, termasuk
  lewat alias (An-Nisa: 58).
- **`hisab.catat()`** — catatan audit bertimestamp, persisten, dan
  berantai hash; `hisab.verifikasi()` menangkap tamper.
- **`tawakkal`** — penanganan galat: ikhtiar dulu, lalu serahkan dengan anggun.

Namanya dari Al-Ikhlas: *"Qul huwallahu ahad"* — Katakanlah: Dialah Allah
Yang Maha Esa. Spesifikasi lengkap: [SPEC.md](SPEC.md).

## Mulai cepat

THE ONES mendefinisikan dirinya lewat [SPEC.md](SPEC.md) dan
implementasi self-host-nya, [`selfhost/theones.ones`](selfhost/theones.ones)
— interpreter THE ONES yang ditulis dalam THE ONES sendiri.
`theones.py` hanyalah **runtime bootstrap** (Python 3 stdlib, tanpa
dependensi): pencetak pertama yang menjalankan interpreter itu.

```bash
python3 theones.py examples/sapa.ones
```

Atau pasang sebagai perintah `theones` (Python 3, tanpa dependensi):

```bash
pip install -e .
theones examples/sapa.ones
```

Atau lewat interpreter THE ONES sendiri:

```bash
python3 theones.py selfhost/theones.ones examples/sapa.ones
```

```
Assalamualaikum, Miftah
=== HISAB ===
1. sapa selesai [2026-12-11T12:00:00+07:00 #a1b2c3d4e5f6]
```

## Contoh

```theones
bismillah
niat: "menyapa dengan baik"

surah Sapa:
    ayat utama:
        amanah nama = "Miftah"
        jika tabayyun(nama) maka:
            ucap("Assalamualaikum, " + nama)
        hisab.catat("sapa selesai")
```

Pembagian waris dengan pecahan An-Nisa: 11-12 (`examples/waris.ones`;
contoh kasus istri + ibu + satu anak laki-laki, ada anak sehingga istri
1/8 dan ibu 1/6, sisa untuk anak laki-laki — bukan pola untuk semua
keluarga, dan alat belajar ini bukan fatwa faraidh):

```
Harta waris: Rp120000000
Istri (1/8): Rp15000000
Ibu (1/6): Rp20000000
Anak laki-laki (sisa): Rp85000000
Timbangan lurus: total bagian sama dengan harta.
=== HISAB ===
1. pembagian waris selesai dan terverifikasi [2026-12-11T12:00:00+07:00 #a1b2c3d4e5f6]
```

Data dari luar berstatus haram sampai diverifikasi dan dibersihkan
(`examples/amanah.ones`):

```
Kiriman belum terverifikasi, dibersihkan dulu...
Pesan aman: scriptalert(xss)/scriptHalo dunia
Tertangkap tawakkal: Baris 18: Data haram tidak boleh diucapkan. ...
=== HISAB ===
1. kiriman diverifikasi, dibersihkan, lalu disampaikan
```

Refrain Ar-Rahman sebagai loop (`examples/refrain.ones`) mencetak
*"Fabiayyi ala'i rabbikuma tukadzdziban"* untuk setiap nikmat dalam daftar.

## Struktur repo

```
theones.py          runtime bootstrap (Python stdlib) — pencetak pertama
pyproject.toml      kemasan pip: pip install -e . -> perintah theones
Makefile            make tes | make bukti | make format-cek | make bersih
SPEC.md             spesifikasi bahasa v0.3
pustaka/            pustaka standar .ones: matematika, teks, zakat, waris
                    (termasuk 'aul/radd/saudara), muamalah, ibadah, hijriah
repl.py             REPL interaktif berniat, hisab saat keluar
alat/format.py      formatter indentasi (idempoten, --cek untuk CI)
alat/analisis.py    pemeriksa statis aliran halal/haram + amanah + niat
editor/vscode/      syntax highlighting VS Code (pasang manual)
sistem/vm-standalone/theones-vm  satu berkas mandiri: compiler+VM subset
examples/           sapa, waris, refrain, amanah, belajar-01..04, kamus,
                    untuk-setiap, zakat, muamalah, ibadah,
                    manajemen-yusuf, impor (.ones)
selfhost/theones.ones  interpreter THE ONES dalam THE ONES (self-hosting)
kerja/              program kerja sungguhan (audit bug bounty) + penjelasannya
docs/belajar.md     tutorial pemula & anak-anak Muslim
docs/keamanan-kontrak.md  desain halal/haram untuk keamanan smart contract
docs/self-hosting.md  bootstrap dengan jujur + peta jalan kemandirian
docs/bukti.md       yang terbukti + cara membuktikannya (bash bukti.sh)
docs/sari-alquran.md  peta sari Al-Qur'an per ranah → fitur/pustaka/contoh
docs/hadits.md      fungsi hadits: implementasi contoh resmi + sanad/tabayyun
docs/ilmuwan.md     perintah ilmu Al-Qur'an + metode ilmuwan Muslim → THE ONES
docs/keterbatasan.md  batas jujur: yang sudah diperbaiki, yang belum terbukti
docs/performa.md      benchmark nyata empat jalur + biaya aturan eksplisit
kripto/             vault amanah kripto: model .ones, compiler EVM langsung
                    (tanpa Solidity); AmanahVault.sol hanya jembatan/referensi
                    pembanding, bukan jalur utama dan bukan untuk dana nyata
docs/kripto.md      prinsip THE ONES di sistem kripto
docs/kripto-evm.md  THE ONES -> bytecode EVM langsung, tanpa jembatan Solidity
bukti.sh            bukti yang bisa dijalankan: invarian + self-host berlapis dua
tests/run_tests.py  suite penuh: contoh, galat, self-host, properti (109 pemeriksaan)
tests/test_properti.py  1.980 kasus acak ber-seed, invarian prinsip ditegakkan
CHANGELOG.md        hisab versi
```

Baru belajar? Mulai dari [docs/belajar.md](docs/belajar.md).
Mau berkontribusi? Baca [CONTRIBUTING.md](CONTRIBUTING.md).

Jalankan tes:

```bash
python3 tests/run_tests.py
bash bukti.sh   # bukti: 1.980 kasus invarian + THE ONES di atas THE ONES
```

## Prinsip inti → aturan bahasa

1. **BISMILLAH** — mulai dengan niat yang benar; `niat` wajib dinyatakan.
2. **TABAYYUN** (Al-Hujurat: 6) — verifikasi sebelum percaya; fungsi bawaan.
3. **AMANAH** (An-Nisa: 58) — titipan tidak diubah, data haram tidak masuk titipan halal.
4. **IHSAN** (Al-Baqarah: 195) — kerjakan sebaik-baiknya, sampai ke sel-selnya.
5. **ADIL** (Ar-Rahman: 7-9) — timbangan lurus; yang bersih dikatakan bersih.
6. **SABAR** (Al-Baqarah: 153) — sabar dan shalat sebagai penolong;
   istiqamah (konsisten, tetap jalan) adalah penerapan desainnya.
7. **SYURA** (Asy-Syura: 38) — keputusan besar dimusyawarahkan.
8. **HISAB** (Al-Isra: 14) — semua tercatat, bisa diaudit ulang.
9. **LARANGAN MERUSAK** (Al-Baqarah: 11) — jangan membuat kerusakan
   di bumi; dalam desain: tidak merusak dan tidak mengambil hak orang.
10. **TAWAKKAL** (Ali Imran: 159) — setelah ikhtiar maksimal, serahkan.

Peta lengkapnya per ranah — akidah, ibadah, muamalah, akhlak,
keluarga/waris, keadilan/kepemimpinan, kisah para nabi, alam/ilmu,
akhirat/hisab — ada di [docs/sari-alquran.md](docs/sari-alquran.md).
Itu sari prinsip masyhur untuk memandu desain bahasa, bukan pengganti
tafsir atau fatwa. Rincian ibadah yang tidak disebut Al-Qur'an (mis.
jumlah rakaat, nisab zakat) bersumber dari hadits — lihat
[docs/hadits.md](docs/hadits.md); angka-angkanya model belajar dengan
sumber kitab/perawi masyhur, bukan fatwa.

## Roadmap

- [x] v0.1: interpreter, niat/bismillah wajib, halal/haram, amanah, hisab, tawakkal
- [x] v0.2: impor antar-surah, `baca_berkas`, fungsi daftar/teks, tutorial belajar,
      program kerja audit, desain keamanan kontrak
- [x] v0.3: kamus (dictionary), `untuk setiap`, pecahan eksak, tanggal/waktu,
      galat dwibahasa, pustaka standar (matematika, teks, zakat, waris)
- [x] Pemeriksa statis aliran halal/haram (`alat/analisis.py`)
- [x] Mode `--tafsir` (jelaskan program tanpa menjalankan), debugger
      (`alat/debug.py`), LSP (`editor/lsp.py` + ekstensi VS Code)
- [x] REPL interaktif (`repl.py`)
- [x] Syntax highlighting (VS Code, pasang manual) dan formatter (`alat/format.py`)
- [x] Self-hosting: interpreter THE ONES dalam THE ONES (`selfhost/theones.ones`),
      `argumen()` untuk argumen baris perintah
- [x] Compiler THE ONES → bytecode + VM kecil, ditulis dalam THE ONES
      (`sistem/`; kemasan satu berkas mandiri `sistem/vm-standalone/`)
- [x] Compiler subset THE ONES → C99 → biner native (`sistem/ke-c/`,
      terbukti sapa/refrain/waris-mini tanpa Python saat runtime)
- [ ] Compiler bahasa penuh → kode mesin; `theones.py` pensiun jadi arsip bootstrap
- [x] Pustaka lanjutan: kalender hijriah tabular, waris lengkap
      ('aul/radd/saudara/kakek/nenek) — batasnya di docs/keterbatasan.md
- [ ] Transpiler subset kontrak → Solidity sebagai jembatan/referensi saja
      (jalur utama tetap .ones → bytecode; lihat docs/keamanan-kontrak.md)

---

*THE ONES adalah gagasan asli Miftahul Amin. Dibangun bersama Muse.*
