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
  (±192 KB, shebang, tanpa impor repo, stdlib saja) yang bisa
  disalin sendirian ke mesin lain dan tetap mengompilasi +
  menjalankan program subset. Itu kemandirian **distribusi**.
  Subset compiler v0.5 (ayat berparameter + rekursi, `impor`
  pustaka di-inline, daftar/kamus/indeks, `untuk setiap`,
  `tawakkal`, builtin murni) mengompilasi **seluruh 17
  `examples/*.ones`**; keluarannya sama dengan jalan langsung
  (16 persis; `amanah.ones` sama kecuali redaksi pesan galat
  tawakkal). Lebih jauh: `selfhost/theones.ones`,
  `sistem/compiler.ones`, dan `sistem/vm.ones` **sendiri**
  terkompilasi ke `.tbc` dan jalan di VM — interpreter self-host
  terkompilasi menafsirkan `sapa.ones` dengan benar, dan compiler
  terkompilasi menghasilkan bytecode sapa yang identik byte-per-
  byte. Bukti: `tests/test_v05_bootstrap.py`, `sistem/contoh/`.

  **Angka bootstrap** (potret 2026-12-11; hitung ulang dengan
  perintah di bawah — angka bergerak selama pengembangan):

  | Bagian | Baris | Bahasa |
  |---|---:|---|
  | Runtime bootstrap `theones.py` | 2.557 | Python |
  | Interpreter self-host `selfhost/theones.ones` | 2.280 | THE ONES |
  | Compiler `sistem/compiler.ones` | 830 | THE ONES |
  | VM `sistem/vm.ones` | 717 | THE ONES |
  | Alat Python (`repl.py` + `alat/*.py`) | 1.472 | Python |
  | Perekat/pembangun standalone `bangun.py` | 312 | Python |
  | Tes `tests/*.py` | 4.085 | Python |

  Implementasi bahasa dalam THE ONES sendiri (self-host +
  compiler + VM) = **3.827 baris (59,9%)** berbanding runtime
  Python **2.557 baris (40,1%)** dari total keduanya. Tetapi
  persentase baris bukan kemandirian: tanpa Python 3, **0%**
  jalur VM/compiler/self-host di atas bisa mulai jalan, karena
  semuanya dieksekusi `theones.py` (tertanam di `theones-vm`).
  Yang menyusut adalah *logika bahasa* yang harus ditulis ulang
  untuk pensiun: tersisa memporting VM `.tbc` (717 baris
  spesifikasi hidup) ke native, bukan seluruh bahasa.

  ```sh
  wc -l theones.py selfhost/theones.ones sistem/compiler.ones \
        sistem/vm.ones repl.py alat/*.py \
        sistem/vm-standalone/bangun.py tests/*.py
  ```

  Penghalang subset yang tersisa, persisnya: `kelas`/medan/metode
  dan closure/ayat-sebagai-nilai (selain pemeriksa `tabayyun`)
  belum masuk compiler/VM; `impor` bersarang hanya relatif
  terhadap program utama; registri amanah-beku VM memeriksa
  kesamaan nilai (wadah lain yang sama persis ikut tertolak);
  dan kecepatannya lambat (kompilasi self-host ±1 menit,
  menjalankannya di VM ±30 detik untuk sapa).
- **Langkah native pertama sudah ada:** `sistem/ke-c/` mengompilasi
  subset `.ones` → C99 → biner native (`cc`), terbukti pada
  `sapa.ones`, `refrain.ones`, dan `waris-mini.ones`: biner ELF
  hanya bergantung pada libc, **tanpa Python saat runtime**, dan
  keluarannya identik dengan interpreter (selain sufiks
  waktu/hash hisab). Angka di biner adalah pecahan eksak
  (`struct Pecahan`), jadi 1/8 tetap eksak di kode mesin.
- **Subset native diperluas:** daftar angka/teks, kamus sederhana
  berkunci teks, dan fungsi pengguna rekursif (termasuk rekursi
  bersama) kini terkompilasi; `fib(20)` native identik dengan
  interpreter (`tests/test_ke_c.py` 56 pemeriksaan).
- **Masih:** subset itu tetap disengaja terbatas (tanpa
  kelas/impor/closure/jaringan/berkas/tawakkal; kontainer homogen
  saja; hisab native tanpa rantai hash; batas di
  `sistem/ke-c/README.md`). Di luar subset, program tetap butuh
  runtime bootstrap `theones.py` (**Python 3**), dan compiler-nya
  sendiri masih berjalan di atas Python. Kemandirian runtime
  **penuh** belum tercapai; yang tercapai adalah bukti jalur
  keluarnya. Jalan lanjutannya: perluas subset compiler ke-C
  (atau porting VM ke C/Rust) sampai `theones.py` pensiun jadi
  arsip.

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
- **Mode `--tafsir`** — `python3 theones.py --tafsir program.ones`
  (`alat/tafsir.py`): menjelaskan niat, amanah, gerbang
  tabayyun/taubat, titik hisab, perulangan, dan ayat program
  dalam bahasa Indonesia sederhana, **tanpa menjalankannya**.
  Batasnya: penjelasan struktur AST, bukan bukti program benar.
- **Debugger** — `alat/debug.py`: breakpoint per baris, langkah,
  jalan, intip variabel beserta label halal/haram dan amanah;
  perintah dari stdin sehingga bisa di-script untuk tes.
  Batasnya: debugger baris-pernyataan di runtime bootstrap,
  bukan debugger biner/DAP.
- **Language server (LSP)** — `editor/lsp.py`: server stdio
  JSON-RPC (diagnostik dari `alat/analisis.py`, hover kata kunci,
  completion kata kunci/builtin), dihubungkan ke ekstensi VS Code
  oleh `editor/vscode/extension.js` tanpa dependensi npm.
  Batasnya: belum diuji di VS Code sungguhan (tidak ada GUI di
  lingkungan pengembangan kami), belum di Marketplace, dan
  fiturnya diagnostik/hover/completion saja — belum
  go-to-definition/rename/format-on-save.

Yang masih belum ada: paket instalasi resmi (pip/Homebrew/apt)
dan publikasi Marketplace.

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
| Bahasa minim (closure/tulis berkas) | Closure + `tulis_berkas` tersandbox | Kelas + ambil_url masuk v0.5 (bootstrap); closure self-host menangkap variabel (paritas bootstrap); hisab-HMAC/ambil_url/kelas belum di self-host; alias-mutasi self-host masih divergen |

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

Masih awal, itu fakta — dan ini bagian yang **tidak bisa
diselesaikan dengan kode**: repo berumur hitungan hari, commit
masih belasan, star/fork masih nol atau nyaris nol, kontributor
sedikit, belum ada pengguna produksi yang diketahui. Komponen
vault kripto dan kalkulator fikih tetap model eksperimental:
kehati-hatian tinggi, bukan untuk dana atau keputusan hukum
nyata, sampai ada audit independen dan pemakaian dunia nyata
yang teruji. Belum ada panduan troubleshooting lengkap, standar
rilis, atau pengujian lintas platform yang luas (tes berjalan di
Linux/Python 3; Windows/macOS belum diverifikasi rutin). Yang
sudah ada: README, SPEC, tutorial belajar, CONTRIBUTING,
CHANGELOG, template issue, dokumen bukti dan keterbatasan ini.
Kematangan ekosistem hanya tumbuh bersama waktu dan komunitas —
atau tidak tumbuh; itu belum terbukti juga, dan kami tidak
mengklaim sebaliknya.

## Ringkasan timbangan

| Kritik | Status |
|---|---|
| Bootstrap Python | Distribusi mandiri satu berkas + compiler subset ke C/biner native terbukti; bahasa penuh masih butuh Python |
| Tooling (REPL/formatter/analisis/highlighting) | Sudah dibangun + dites, ditambah `--tafsir`, debugger, LSP; Marketplace/paket instalasi belum |
| Kalender Hijriah | Sudah (tabular; bukan penentu rukyat) |
| Waris 'aul/radd/saudara | Sudah (penyederhanaan + ikhtilaf dicatat; bukan fatwa) |
| Transpiler Solidity | Bukan jalur utama; EVM langsung sudah ada |
| Audit keamanan independen | **Belum** — bukti internal saja, jangan pakai dana nyata |
| Metafora vs fikih | Diakui: model program, bukan fatwa |
| Komunitas/dokumentasi operasional | Masih awal; belum terbukti adopsi |

## 4. Gelombang hardening berikutnya (fuzz, performa, packaging)

Menjawab kritik lanjutan poin per poin:

- **Fuzzing** — `tests/test_fuzz.py`: 5.555 sumber acak ber-seed
  (sup token, mutasi program sah, generator valid-ish) × 3 API
  (interpreter, analisis, tafsir) = 16.665 panggilan, 0
  crash/hang. Probe awal menemukan dan memperbaiki crash nyata:
  RecursionError sarang dalam, struktur berputar, ledakan
  eksponensial teks/daftar/angka (kini batas ukuran nilai),
  literal raksasa, inf/nan, kunci kamus tak-hashable,
  `berhenti`/`lanjut` menembus batas ayat, jalur NUL, UTF-8
  rusak, dan hang eksponensial di pemeriksa statis. Tetap bukan
  jaminan bebas bug: fuzz ber-seed di Linux, bukan audit
  independen atau review banyak kontributor.
- **Performa terukur, bukan diklaim** — `alat/benchmark.py` +
  `docs/performa.md`: angka nyata empat jalur (bootstrap,
  self-host, VM, native C). Self-host/VM 40–60× lebih lambat
  dari bootstrap pada beban hitung (dua lapis penafsiran);
  native ±1–2 ms tapi startup-dominated. Aturan eksplisit
  (niat/amanah/taint/hisab/pecahan eksak) memang berbiaya;
  bahasa ini tidak mengklaim performa komputasi umum setara
  bahasa mainstream.
- **Packaging** — `pyproject.toml` (`pip install -e .` memberi
  perintah `theones`), `Makefile` (tes/bukti/format-cek/
  benchmark/bersih), dan pembangun `.vsix` murni Python
  (`editor/vscode/bangun-vsix.py`, tanpa npm). Belum di
  Marketplace/PyPI; instalasi non-editable belum menyertakan
  `alat/` sehingga `--tafsir` butuh checkout.
- **Tetap belum:** audit keamanan independen (vault kripto/EVM
  tetap eksperimen, jangan dana nyata), kode mesin native
  bahasa penuh, adopsi komunitas. Fikih/waris/zakat tetap model
  belajar, bukan fatwa.
