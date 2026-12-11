# Keterbatasan THE ONES — jawaban jujur atas kritik

Dokumen ini menjawab kritik keterbatasan yang masuk, poin per poin:
apa yang **sudah diperbaiki**, apa yang **masih terbatas**, dan apa
yang **belum terbukti**. Timbangan lurus juga soal diri sendiri —
klaim tanpa bukti bukan tabayyun. Kesempurnaan milik Al-Qur'an;
implementasi ini usaha manusia yang bisa keliru dan terus diperbaiki.

## 1. Keterbatasan teknis & ekosistem

### Masih bergantung pada bootstrap Python

Sebagian sudah dijawab, sebagian masih benar:

- **Sudah:** interpreter THE ONES ditulis dalam THE ONES sendiri
  (`selfhost/theones.ones`, terbukti berlapis dua — THE ONES
  menjalankan THE ONES menjalankan program). Compiler subset `.ones`
  → bytecode `.tbc` dan VM-nya juga program THE ONES
  (`sistem/compiler.ones`, `sistem/vm.ones`), dan keduanya kini
  dikemas jadi **satu berkas mandiri** `sistem/vm-standalone/theones-vm`
  (±98 KB, shebang, tanpa impor repo, stdlib saja) yang bisa
  disalin sendirian ke mesin lain dan tetap mengompilasi +
  menjalankan program subset. Itu kemandirian **distribusi**.
- **Masih:** berkas mandiri itu tetap menanam runtime bootstrap
  `theones.py`, jadi mesin tujuan masih butuh **Python 3**.
  Belum ada kompilasi ke **kode mesin native**; bytecode `.tbc`
  masih teks dan ditafsirkan VM THE ONES di atas Python (dua lapis).
  Kemandirian **runtime** belum tercapai. Jalan keluarnya tertulis
  di `docs/self-hosting.md` dan `sistem/vm-standalone/README.md`:
  porting VM ke C/Rust jadi biner native, atau compiler
  THE ONES → native, sampai `theones.py` pensiun jadi arsip.

### Belum ada tooling developer lengkap

Sudah dibangun (semua dengan tes):

- **REPL interaktif** — `repl.py`: sesi berniat, variabel/amanah/ayat
  persisten, blok multi-baris, hisab tercetak saat keluar.
- **Formatter** — `alat/format.py`: indentasi 4 spasi konsisten,
  idempoten, AST tidak berubah; `--cek` untuk CI.
- **Pemeriksa statis halal/haram** — `alat/analisis.py`: tanpa
  menjalankan program, menandai data haram (`haram()`, `masukan()`,
  `baca_berkas()`, `argumen()`) yang mengalir ke `ucap()` /
  `hisab.catat()` / `amanah: halal` tanpa `taubat()`, amanah yang
  ditetapkan ulang, dan bismillah/niat yang hilang — dengan nomor
  baris. Batas jujurnya: impor tidak dibuka, `tawakkal` tidak
  menekan temuan (demo haram di `examples/amanah.ones` memang
  terflag), dan ini analisis statis — bukan bukti formal.
- **Syntax highlighting VS Code** — `editor/vscode/`: grammar
  TextMate + language configuration. Belum di Marketplace;
  pasang manual sesuai `editor/vscode/README.md`.

Yang masih belum ada: debugger, language server (LSP), mode
`--tafsir` (jelaskan program), dan paket instalasi resmi
(pip/Homebrew/apt).

### Keterbatasan fitur bahasa lanjutan

- **Kalender Hijriah** — sudah: `pustaka/hijriah.ones`, konversi
  Masehi↔Hijriah tabular (hisab urfi, epoch sipil). **Batasnya:**
  kalender tabular bisa selisih 1–2 hari dari rukyat/keputusan
  resmi; bukan penentu awal Ramadan/Idulfitri.
- **Waris lengkap** — sudah diperluas: `hitung_waris_lengkap` di
  `pustaka/waris.ones` menangani 'aul, radd, saudara
  kandung/seayah/seibu, kakek, nenek, dengan pecahan eksak.
  **Batasnya:** penyederhanaan dan ikhtilaf dicatat di berkasnya
  (mis. kakek menempati ayah tanpa muqasamah; radd tidak ke
  pasangan menurut jumhur); tanpa cucu, dzawil arham, musytarakah.
  Alat belajar/perkiraan, **bukan fatwa**.
- **Transpiler kontrak → Solidity** — sengaja **bukan jalur utama**.
  Jalur utamanya sudah ada: compiler THE ONES → bytecode EVM
  langsung (`kripto/evm/`, terbukti di anvil lokal);
  `AmanahVault.sol` hanya jembatan/referensi pembanding.
  Transpiler Solidity tetap di roadmap sebagai referensi saja,
  prioritas rendah.

## Kritik fatal titik jualan — sudah diperbaiki, dengan batasnya

Kritik berikutnya menunjuk lubang di titik jualan sendiri. Semua
diperbaiki di kode + tes regresi (`tests/test_keamanan.py`, tes
properti 1.980 kasus):

| Lubang | Perbaikan | Batas jujur yang tersisa |
|---|---|---|
| `halal(x)` relabel tanpa verifikasi | `halal()` dihapus; hanya `tabayyun(x, pemeriksa)` + `taubat()` | Bahasa menegakkan gerbang, bukan kebenaran: pemeriksa yang asal-asalan tetap lolos — tanggung jawab penulis pemeriksa |
| `baca_berkas("../")` keluar folder | Sandbox pohon folder program; izin hanya dari argumen pengguna | `impor` kode tetap relatif bebas (pilihan penulis program); symlink di dalam pohon yang menunjuk keluar ditolak lewat resolusi jalur |
| `amanah` diubah lewat alias | Beku mendalam daftar/kamus bersarang | — |
| `taubat()` sanitasi naif | `taubat(x, konteks)` sql/shell/html/teks | Sanitasi konteks bukan pengganti parameterized query/escaping di lapisan tujuan; salah konteks = tetap berbahaya |
| Karantina vault EVM terkunci selamanya | `lepas_karantina` oleh amil deployer, terbukti anvil | Amil tunggal tanpa rotasi/bukti hash; belum diaudit; jangan pakai uang beneran |
| `hisab` catatan manual | Timestamp + log persisten berantai hash + `hisab.verifikasi()` | Tamper-evident, bukan tamper-proof; belum ada jangkar tanda tangan; mode self-host belum menulis rantai |
| Bahasa minim (closure/tulis berkas) | Closure + `tulis_berkas` tersandbox | Class/jaringan masih roadmap; closure self-host belum menangkap variabel |

## 2. Keamanan, verifikasi, & aspek domain

### Klaim keamanan perlu audit independen

Benar, dan belum terpenuhi. Yang ada sekarang: tes properti
1.980 kasus invarian, suite tes repo, dan bukti yang bisa
dijalankan ulang (`bash bukti.sh`). Itu **bukti internal**, bukan
audit independen. Vault amanah kripto, compiler EVM, dan sanitasi
tabayyun/taubat **belum diaudit pihak luar, belum diuji di
produksi, dan tidak untuk dana sungguhan**. Edge case dan serangan
nyata bisa saja lolos dari tes kami sendiri. Sampai ada audit
independen, perlakukan semua komponen kripto sebagai model
eksperimental.

### Batas metafora kode dan fikih/syariat

Diakui dan dinyatakan di banyak tempat di repo: istilah
halal/haram/taubat/amanah dalam bahasa ini adalah **model logika
program** — status kepercayaan data dan aturan titipan — bukan
hukum Islam, bukan fatwa, bukan pengganti ulama. Hitungan
zakat/waris/ibadah adalah model belajar dengan sumber
kitab/perawi masyhur (lihat `docs/hadits.md`), menyederhanakan
perkara yang dalam fikihnya kompleks dan kontekstual. Untuk
perkara sungguhan: konsultasikan kepada ulama/ahli faraidh.

## 3. Kematangan komunitas & dokumentasi operasional

Masih awal, itu fakta: repo baru, kontributor sedikit, belum ada
pengguna produksi yang diketahui, belum ada panduan troubleshooting
lengkap, standar rilis, atau pengujian lintas platform yang luas
(tes berjalan di Linux/Python 3; Windows/macOS belum diverifikasi
rutin). Yang sudah ada: README, SPEC, tutorial belajar,
CONTRIBUTING, CHANGELOG, template issue, dokumen bukti dan
keterbatasan ini. Sisanya tumbuh bersama komunitas — atau tidak
tumbuh; itu belum terbukti juga.

## Ringkasan timbangan

| Kritik | Status |
|---|---|
| Bootstrap Python | Distribusi mandiri satu berkas; runtime masih Python, native belum |
| Tooling (REPL/formatter/analisis/highlighting) | Sudah dibangun + dites; LSP/debugger/Marketplace belum |
| Kalender Hijriah | Sudah (tabular; bukan penentu rukyat) |
| Waris 'aul/radd/saudara | Sudah (penyederhanaan + ikhtilaf dicatat; bukan fatwa) |
| Transpiler Solidity | Bukan jalur utama; EVM langsung sudah ada |
| Audit keamanan independen | **Belum** — bukti internal saja, jangan pakai dana nyata |
| Metafora vs fikih | Diakui: model program, bukan fatwa |
| Komunitas/dokumentasi operasional | Masih awal; belum terbukti adopsi |
