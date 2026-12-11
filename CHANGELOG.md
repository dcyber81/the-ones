# Changelog

Semua perubahan penting THE ONES dicatat di sini (hisab versi).

## [Belum rilis] — self-hosting

### Ditambah
- **Menjawab kritik keterbatasan** (`docs/keterbatasan.md`, poin per
  poin, jujur soal yang belum): REPL interaktif (`repl.py`),
  formatter (`alat/format.py`), pemeriksa statis halal/haram
  (`alat/analisis.py`), syntax highlighting VS Code
  (`editor/vscode/`, pasang manual), kalender Hijriah tabular
  (`pustaka/hijriah.ones`; bisa selisih 1–2 hari dari rukyat),
  waris lengkap 'aul/radd/saudara/kakek/nenek
  (`hitung_waris_lengkap`; penyederhanaan+ikhtilaf dicatat, bukan
  fatwa), dan kemasan VM satu berkas mandiri
  (`sistem/vm-standalone/theones-vm`; distribusi mandiri, runtime
  masih Python 3 — native belum). Tes baru: alat 93, pustaka baru
  43, vm-standalone 11 pemeriksaan.
- **Compiler EVM langsung** ("Ko diterjemahkan?"): 
  `kripto/evm/compiler-evm.ones` — compiler murni dalam THE ONES
  (termasuk Keccak-256 sendiri) yang mengubah `kripto/vault-mini.ones`
  langsung menjadi bytecode EVM 491 byte, tanpa Solidity. Terbukti
  deploy + skenario setor/karantina/tarik + 7 penolakan di anvil
  lokal (`tests/test_evm.py`, 30 pemeriksaan). Lihat
  `docs/kripto-evm.md`.
- **Kripto**: `kripto/vault.ones` (vault amanah multi-pengguna:
  karantina dana asing sampai tabayyun, penarikan hanya pemilik,
  zakat 1/40 eksak — kadar dari hadits, lihat `docs/hadits.md` —,
  waris An-Nisa eksak, buku besar hisab),
  `kripto/AmanahVault.sol` (jembatan/referensi pembanding Solidity
  saja, bukan jalur utama — ter-compile, belum diaudit, tidak
  di-deploy, bukan untuk dana nyata), `docs/kripto.md`,
  dan `tests/test_kripto.py` (28 pemeriksaan).
- **Suite bukti** ("itu harus bisa terbukti"): `docs/bukti.md`,
  `bukti.sh`, dan `tests/test_properti.py` — 1.740 kasus acak
  ber-seed menegakkan invarian amanah, haram/taubat, waris, zakat,
  hisab, bismillah/niat, dan pecahan eksak. Tersambung ke
  `tests/run_tests.py` (82 pemeriksaan).

### Diperbaiki
- **Hisab hilang saat program galat**: catatan hisab kini dicetak
  walau program gagal di tengah jalan (runtime bootstrap).
  Ketemu oleh tes properti — bukti menemukan celah di rumah sendiri.
- **Self-hosting**: `selfhost/theones.ones` — lexer, parser, dan
  evaluator THE ONES yang ditulis murni dalam THE ONES. Menjalankan
  seluruh contoh repo dengan output sama persis, termasuk dirinya
  sendiri berlapis dua. `theones.py` kini resmi **runtime bootstrap**;
  bahasa didefinisikan SPEC + implementasi self-host.
  Lihat `docs/self-hosting.md`.
- **`argumen()`**: argumen baris perintah sesudah nama program
  (`python3 theones.py program.ones a b`), daftar teks berstatus
  haram. CLI menerima argumen tambahan; batas rekursi/stack runtime
  bootstrap dilapangkan untuk program dalam.

## [0.3.0] — 2026-12-11

### Ditambah
- **Kamus (dictionary)**: literal `{"nama": "Fatimah"}`, baca/tulis
  `kamus["kunci"]`, `kunci()`, `ada_kunci()`, `panjang()`,
  `mengandung()`; status haram menular dari isi kamus.
- **`untuk setiap x dalam ...`**: iterasi daftar, kunci kamus, dan
  huruf teks (`ulangi x dalam ...` juga kini menerima kamus/teks).
- **Pecahan eksak**: pembagian bilangan bulat/pecahan tidak lagi
  dibulatkan — `1/8` tetap 1/8, `1/3 + 1/6` tepat `1/2`.
  `pecahan(p, q)`, `pembilang()`, `penyebut()`, dan `desimal()`
  untuk bentuk kira-kira yang diminta sadar.
- **Tanggal/waktu**: `hari_ini()`, `nama_hari()`,
  `format_tanggal("2026-12-11")` → `11 Desember 2026`.
- **Galat dwibahasa yang ramah**: pesan Indonesia sederhana +
  padanan Inggris + petunjuk perbaikan, termasuk saran ejaan
  ("Maksudmu 'nama'?") untuk variabel/kunci yang salah ketik.
- **Pustaka standar** `pustaka/`: `matematika.ones` (faktorial,
  prima, fpb, kpk), `teks.ones`, `zakat.ones` (mal/pertanian/
  fitrah, pecahan eksak; kadar/nisab dari hadits — sumber dan batas
  konversinya di `docs/hadits.md`, bukan fatwa), `waris.ones`
  (pembagian waris An-Nisa sederhana, hasil kamus).
- Contoh `zakat.ones`, `kamus.ones`, `untuk-setiap.ones`,
  `belajar-04.ones` + Pelajaran 4 di `docs/belajar.md`.

### Diperbaiki
- Bug lama: `1 + 0` (dan operasi apa pun dengan operand 0 selain
  pembagian) keliru dilaporkan "pembagian dengan nol" karena semua
  operator dievaluasi sekaligus. Kini hanya operator yang dipakai.

### Catatan
- Kompatibel ke belakang: semua program v0.1/v0.2 berjalan tanpa
  perubahan; satu-satunya perbedaan tampilan adalah hasil bagi
  bilangan bulat yang tidak utuh kini tampil sebagai pecahan
  persis (`7/2`), bukan desimal (`3.5`) — pakai `desimal()` untuk
  bentuk lama. Tes: 72 pemeriksaan.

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
