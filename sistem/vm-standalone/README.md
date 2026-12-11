# VM standalone — satu berkas `theones-vm`

Langkah kemandirian bootstrap: compiler + VM THE ONES, yang tadinya hanya
bisa jalan dari dalam repo (`python3 theones.py sistem/compiler.ones …`
lalu `python3 theones.py sistem/vm.ones …`), sekarang dikemas jadi **satu
berkas executable** yang bisa disalin sendirian ke mana pun.

## Pakai

```sh
./theones-vm program.ones [argumen...]             # kompilasi + jalankan di VM
./theones-vm program.tbc [argumen...]              # jalankan bytecode;
                                                   # argumen -> argumen() program
./theones-vm --kompilasi program.ones -o program.tbc   # kompilasi saja
./theones-vm --kompilasi program.ones              # bytecode ke stdout
./theones-vm --versi
./theones-vm --bantuan
```

Kode keluar: `0` sukses; `1` berkas tidak terbaca, kompilasi gagal, atau
VM menolak program (mis. data haram sampai ke `UCAP` — `vm.ones` sendiri
selalu keluar 0 dan mencatat galatnya di HISAB, jadi perekat CLI
menerjemahkan `GALAT VM:` menjadi kode keluar 1 agar terlihat shell);
`2` cara pakai salah. Jalur absolut maupun relatif sama-sama diterima,
dari direktori kerja mana pun.

Yang dijalankan tetap program THE ONES yang sama persis: `.ones`
dikompilasi oleh `sistem/compiler.ones` (subset bahasa → bytecode `.tbc`)
lalu bytecode-nya dijalankan oleh `sistem/vm.ones` (stack machine dengan
taint halal/haram, amanah, batas langkah, HISAB). Subset v0.5 mencakup
ayat berparameter + rekursi, `impor` pustaka yang di-inline, daftar/
kamus/indeks, `untuk setiap`, `tawakkal`, dan builtin murni — seluruh
17 `examples/*.ones` terkompilasi dan sama dengan jalan langsung
(`amanah.ones` kecuali redaksi pesan galat tawakkal). Program di luar
subset (kelas/medan, closure) tetap gagal kompilasi dengan pesan galat
yang menyebut penghalangnya, bukan diam-diam jalan lewat jalur lain.
Bahkan `selfhost/theones.ones`, `sistem/compiler.ones`, dan
`sistem/vm.ones` sendiri terkompilasi dan jalan di VM ini (compiler
terkompilasi menghasilkan bytecode sapa yang identik) — lihat
`sistem/contoh/README.md` dan angka bootstrap di
`docs/keterbatasan.md`.

## Isi berkas & cara membangun ulang

`theones-vm` dihasilkan oleh `bangun.py` di direktori ini dan **tidak
boleh diedit langsung**. Isinya berurutan:

1. runtime bootstrap `theones.py` apa adanya (kecuali shebang dan blok
   `__main__`-nya),
2. sumber `sistem/vm.ones` dan `sistem/compiler.ones` tertanam verbatim
   sebagai string (`SUMBER_VM`, `SUMBER_KOMPILER`),
3. perekat CLI kecil (parsing argumen, tangkap stdout compiler sebagai
   bytecode, jalankan VM, terjemahkan penolakan VM jadi kode keluar).

Kepala berkas mencatat sha256 tiap sumber tertanam. Membangun ulang
setelah mengubah `theones.py`, `vm.ones`, atau `compiler.ones`:

```sh
python3 sistem/vm-standalone/bangun.py          # tulis ulang theones-vm
python3 sistem/vm-standalone/bangun.py --cek    # gagal bila theones-vm basi
```

Pembangunan deterministik (tanpa cap waktu): sumber sama → berkas
identik byte-per-byte. `bangun.py` menolak membangun bila ekor
`theones.py` berubah bentuk, daripada menebak.

## Perhitungan bootstrap yang jujur

**Sudah standalone sekarang:**

- Satu berkas, ±192 KB, executable (`#!/usr/bin/env python3`).
- Tanpa repo: tidak mengimpor apa pun dari repo, tidak membaca berkas
  repo; jalan dari direktori mana pun setelah disalin sendirian
  (dibuktikan `tests/test_vm_standalone.py`).
- Tanpa dependensi luar: hanya stdlib Python 3.
- Compiler dan VM-nya sendiri tetap program THE ONES (`compiler.ones`,
  `vm.ones`) — logika bahasa tidak ditulis ulang di Python.

**Belum standalone — sisa bootstrap:**

- **Masih butuh interpreter Python 3 di mesin tujuan.** Runtime yang
  mengeksekusi `vm.ones`/`compiler.ones` adalah `theones.py` tertanam;
  tanpa Python 3, berkas ini tidak jalan. Ini kemandirian *distribusi*,
  belum kemandirian *runtime*.
- **Belum kode mesin native.** Tidak ada biner ELF/Mach-O/PE; bytecode
  `.tbc` adalah teks yang ditafsirkan VM THE ONES di atas interpreter
  Python — dua lapis penafsiran.
- Subset compiler belum bahasa penuh: kelas/medan/metode dan closure
  belum bisa lewat jalur ini (galat compiler menyebutnya).

**Jalan keluar dari sisa bootstrap itu** (belum dikerjakan di sini):
menulis VM `.tbc` dalam C/Rust lalu mengompilasinya jadi biner native
sungguhan (bytecode dan semantik halal/haram/amanah/HISAB-nya sudah
tetap, tinggal porting mesinnya), atau compiler THE ONES → kode native.
Sampai salah satu itu ada, klaim yang benar adalah: *satu berkas, tanpa
repo, stdlib saja — tapi tetap di atas Python 3.*
