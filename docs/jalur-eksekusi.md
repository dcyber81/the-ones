# Jalur Eksekusi THE ONES — mana dipakai kapan

THE ONES punya beberapa jalur eksekusi. Semuanya menjalankan
semantik inti yang sama (`docs/spesifikasi-inti-1.0.md`); bedanya
cakupan fitur, kecepatan, dan ketergantungan. Dokumen ini jujur
soal status masing-masing — tidak ada jalur yang diklaim lebih
matang dari buktinya.

| Jalur | Perintah | Cakupan | Butuh Python | Pakai untuk |
|---|---|---|---|---|
| **Bootstrap** | `python3 theones.py program.ones` | penuh (semua fitur SPEC) | ya, 3.x stdlib | jalur utama harian: belajar, aplikasi, pustaka |
| **Self-host** | `python3 theones.py selfhost/theones.ones program.ones` | inti + sebagian besar fitur; closure tangkap variabel & kelas/jaringan menyusul | ya (satu lapis di bawahnya) | bukti bahasa berdiri di atas kakinya; uji paritas |
| **VM bytecode** | `sistem/vm-standalone/theones-vm program.ones` | subset compiler (ekspresi, amanah, jika, ulangi, ucap, hisab) | ya, tertanam di berkasnya | distribusi satu berkas; program subset |
| **Compiler EVM** | `kripto/evm/compiler-evm.ones` | subset kontrak vault | ya, untuk compiler-nya | bytecode EVM langsung tanpa Solidity; bukti lokal saja |
| **Compiler C (subset)** | `sistem/ke-c/` | subset aritmetika/teks contoh | tidak untuk binary hasilnya | bukti keluar bootstrap; belum bahasa penuh |

## Rekomendasi

- **Belajar & memakai bahasa:** jalur bootstrap. Paling lengkap,
  pesan galat paling baik, REPL (`repl.py`) dan alat lain
  (`alat/format.py`, `alat/analisis.py`, `alat/debug.py`,
  `editor/lsp.py`) bekerja di atasnya.
- **Membuktikan kemandirian bahasa:** self-host, termasuk berlapis
  dua (THE ONES menjalankan THE ONES menjalankan program) —
  diuji di `tests/run_tests.py`.
- **Mengirim program subset ke mesin lain:** VM satu berkas.
- **Kontrak:** compiler EVM adalah bukti konsep lokal (anvil),
  **bukan** untuk dana sungguhan; belum diaudit.

## Batas eksekusi yang berlaku di semua jalur

- Batas langkah interpreter: bawaan 100.000.000 pernyataan
  (`THEONES_BATAS_LANGKAH`, `0` = tanpa batas); VM: 1.000.000
  langkah. Loop tak berujung berhenti dengan galat jelas, bukan
  hang.
- Batas rekursi ayat: bawaan 10.000 (`THEONES_BATAS_REKURSI`).
- Galat batas tidak ditangkap `tawakkal` (spesifikasi inti §5, §8).
- `ambil_url`: https saja, maks 5 detik dan 1 MB, penjaga SSRF.

## Arah pematangan

Jalur utama jangka panjang adalah **compiler** (subset → bytecode
→ native), dengan bootstrap menyusut sampai pensiun. Urutan yang
realistis: perluas subset compiler sampai menelan inti bahasa,
lalu porting VM ke bahasa native. Sampai itu terbukti, bootstrap
tetap jalur yang didukung penuh — kemandirian runtime dinyatakan
apa adanya di `docs/keterbatasan.md`, tidak diklaim selesai.
