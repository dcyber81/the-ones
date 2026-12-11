# Checklist Stabilitas THE ONES — lima fondasi

Peta jujur: fondasi bahasa stabil lawan status THE ONES hari ini.
**Selesai** = terbukti oleh tes/dokumen di repo. **Sebagian** =
ada tetapi belum penuh. **Belum** = roadmap, dinyatakan terbuka.
Kesempurnaan milik Al-Qur'an; implementasi ini usaha manusia yang
terus disesuaikan — checklist ini alat ukur selisihnya.

## 1. Spesifikasi tegas & terukur

- [x] **Selesai** — Spesifikasi inti dibekukan:
  `docs/spesifikasi-inti-1.0.md` (sintaks, ruang lingkup, tipe,
  amanah beku mendalam, alur halal/haram, tawakkal, batas
  eksekusi, format galat) tanpa ambiguitas yang diketahui.
- [x] **Selesai** — Kebijakan versi: `docs/versi.md` (semantic
  versioning, janji kompatibilitas mundur, proses deprecation,
  pengecualian celah keamanan).
- [ ] **Sebagian** — Rilis masih 0.x; 1.0.0 dinyatakan bila
  fondasi 2–4 inti terpenuhi. Fitur kelas/jaringan/compiler
  belum beku dan ditandai begitu di SPEC.

## 2. Eksekusi mandiri & performa terprediksi

- [x] **Selesai** — Jalur eksekusi terdokumentasi dan dipilih
  sadar: `docs/jalur-eksekusi.md` (bootstrap/self-host/VM/EVM/C).
- [x] **Selesai** — Batas langkah & rekursi interpreter dengan
  galat Indonesia jelas; loop tak berujung tidak hang dan tidak
  bisa disembunyikan `tawakkal` (`tests/test_tepi.py`).
- [x] **Selesai** — Self-hosting terbukti berlapis dua; VM satu
  berkas mandiri; compiler EVM langsung tanpa Solidity (lokal).
- [ ] **Sebagian** — Bootstrap Python belum pensiun: mesin tujuan
  masih butuh Python 3. Compiler subset belum menelan inti bahasa.
- [x] **Benchmark performa resmi** — `alat/benchmark.py` +
  `docs/performa.md` (angka nyata empat jalur).
- [ ] **Belum** — Kode mesin native untuk bahasa penuh;
  manajemen memori terukur (GC sendiri).

## 3. Pengujian menyeluruh & audit keamanan

- [x] **Selesai** — CI di setiap push/PR:
  `.github/workflows/tes.yml` (Python 3.12, ubuntu, Foundry untuk
  uji rantai lokal EVM) menjalankan suite utama + seluruh
  `tests/test_*.py`.
- [x] **Selesai** — Uji invarian/properti acak ber-seed
  (`tests/test_properti.py`, ribuan kasus), self-host, keamanan
  bypass (`tests/test_keamanan.py`), aplikasi, kripto, EVM,
  pustaka, alat, VM mandiri.
- [x] **Selesai** — Suite tepi/regresi ekstrem
  (`tests/test_tepi.py`): angka raksasa, rekursi dalam, loop tak
  berujung, program kosong, unicode, sintaks rusak, daftar besar —
  semua berakhir galat anggun atau hasil benar, tidak crash/hang.
- [ ] **Belum** — Audit keamanan **independen** (pihak luar) atas
  tabayyun/hisab/vault. Bukti internal bukan audit.
- [ ] **Belum** — Fuzzing parser berkelanjutan; uji lintas OS
  (baru Linux/CI ubuntu); uji beban dunia nyata.

## 4. Tooling pengembang matang

- [x] **Selesai** — REPL (`repl.py`), formatter (`alat/format.py`),
  pemeriksa statis halal/haram (`alat/analisis.py`), mode
  `--tafsir`, debugger (`alat/debug.py`), LSP (`editor/lsp.py`),
  syntax highlighting VS Code (`editor/vscode/`).
- [x] **Selesai** — Pesan galat dwibahasa dengan nomor baris,
  saran ejaan, dan petunjuk perbaikan.
- [ ] **Sebagian** — Ekstensi VS Code pasang manual, belum di
  Marketplace; LSP minimal (diagnostik/hover/completion dasar).
- [ ] **Belum** — Manajer paket pustaka; installer resmi.

## 5. Pustaka standar kokoh & batas domain jelas

- [x] **Selesai** — Pustaka inti teruji: matematika, teks, zakat,
  waris ('aul/radd/saudara), muamalah, ibadah, hijriah tabular —
  pecahan eksak, kasus klasik + acak.
- [x] **Selesai** — Batas domain tegas di semua tempat: model
  belajar berdasarkan Al-Qur'an dan hadits, **bukan fatwa**;
  vault kripto model/referensi, **bukan untuk dana sungguhan**;
  ikhtilaf dan penyederhanaan dicatat (`docs/keterbatasan.md`,
  `docs/hadits.md`, `docs/sari-alquran.md`).
- [ ] **Sebagian** — Pustaka belum selengkap bahasa matang
  (jaringan hanya GET https terbatas; belum berkas biner, belum
  konkurensi).
- [ ] **Belum** — Adopsi/komunitas: repo baru, belum ada pengguna
  luar yang menguji di dunia nyata. Ini tumbuh dari waktu, tidak
  bisa di-coding.

## Prioritas berikutnya (urutan realistis)

1. Perluas subset compiler sampai menelan inti bahasa → bootstrap
   menyusut terukur.
2. Audit keamanan independen atas gerbang halal/haram + hisab.
3. Fuzzing parser di CI + uji lintas OS.
4. Rilis 1.0.0 bila 1–3 inti terpenuhi; sebelum itu tetap 0.x
   jujur.
