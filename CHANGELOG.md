# Changelog

Semua perubahan penting THE ONES dicatat di sini (hisab versi).

## [0.2.0] — 2026-12-11

### Ditambah
- **Impor antar-surah**: `impor "modul.ones"` di dalam surah — ayat modul
  terdaftar dan bisa dipanggil; `utama` modul tidak ikut dipanggil;
  impor berputar dan nama ayat bentrok ditolak.
- **`baca_berkas(jalur)`**: membaca berkas teks relatif terhadap program;
  isinya data luar, berstatus haram sampai dibersihkan.
- **Fungsi daftar/teks**: `tambah`, `potong`, `pisah`, `gabung`,
  `huruf_besar`, `huruf_kecil`, `rapikan`, `ganti`, `mengandung` —
  semuanya meneruskan status haram.
- Contoh belajar `belajar-01..03.ones` + tutorial `docs/belajar.md`.
- Contoh impor `impor-utama.ones` + `modul-salam.ones`.
- Program kerja sungguhan `kerja/audit-minerva.ones` + `kerja/README.md`.
- Desain keamanan kontrak `docs/keamanan-kontrak.md`.
- `LICENSE` (MIT), `CONTRIBUTING.md`, template issue GitHub.

### Catatan
- Kompatibel ke belakang: semua program v0.1 berjalan tanpa perubahan.
  (`daftar`, indeks, dan `panjang` sudah ada sejak v0.1.)

## [0.1.0] — 2026-12-11

Rilis pertama. Gagasan Miftahul Amin (Miftah).

- Interpreter Python stdlib (`theones.py`): lexer indentasi, parser, evaluator.
- Struktur program: `bismillah` + `niat` wajib, `surah`, `ayat`.
- Kendali alur: `jika/maka/selain`, `ulangi kali/selama/dalam`,
  `berhenti`, `lanjut`, `kembali`.
- Tipe keamanan `halal`/`haram` dengan taint tracking: data haram
  ditolak di `ucap()`, `amanah: halal`, dan `hisab.catat()`;
  `tabayyun()` memverifikasi, `taubat()` membersihkan.
- `amanah` tidak bisa diubah; `hisab.catat()` jejak audit;
  `tawakkal`/`jika_gagal` penanganan galat.
- Contoh: `sapa`, `waris`, `refrain`, `amanah`. Tes: 24 pemeriksaan.
