# Contoh bytecode .tbc

Berkas `.tbc` di sini hasil `sistem/compiler.ones` (subset v0.5)
kecuali `panggil.tbc` dan `haram-ditolak.tbc` yang ditulis tangan
untuk membuktikan opcode lama CALL/RET dan penolakan haram.

| Bytecode | Sumber | Bukti |
|---|---|---|
| `sapa.tbc` | `examples/sapa.ones` | amanah + tabayyun |
| `refrain.tbc` | `examples/refrain.ones` | daftar literal + `ulangi dalam` |
| `waris.tbc` | `examples/waris.ones` | ayat berparameter `bagian()` |
| `zakat.tbc` | `examples/zakat.ones` | `impor` pustaka di-inline + pecahan eksak |
| `evaluator-mini.tbc` | `evaluator-mini.ones` (di sini) | fragmen interpreter recursive-descent |
| `waris-mini.tbc`, `refrain-mini.tbc` | `.ones` di sini | contoh VM lama, dikompilasi ulang |
| `panggil.tbc`, `haram-ditolak.tbc` | tulis tangan | CALL/RET lama; UCAP haram ditolak |

Hasil kompilasi harus sama dengan jalan langsung (keluaran +
HISAB, sesudah normalisasi baris niat VM dan cap HISAB) — dibuktikan
`tests/test_v05_bootstrap.py`. Seluruh 17 berkas `examples/*.ones`
terkompilasi; 16 sama persis, `amanah.ones` sama kecuali redaksi
pesan galat yang ditangkap `tawakkal` (VM tanpa nomor baris/EN).

Bangun ulang satu berkas, mis.:

```sh
python3 theones.py sistem/compiler.ones examples/zakat.ones > sistem/contoh/zakat.tbc
./sistem/vm-standalone/theones-vm sistem/contoh/zakat.tbc
```

Argumen sesudah nama `.tbc` diteruskan ke `argumen()` program,
jadi interpreter self-host hasil kompilasi pun bisa jalan di VM:

```sh
python3 theones.py sistem/compiler.ones selfhost/theones.ones > selfhost.tbc
./sistem/vm-standalone/theones-vm selfhost.tbc examples/sapa.ones
```

(jalankan dari root repo supaya jalur target terbaca sandbox;
kompilasi self-host ±1 menit dan menjalankannya ±30 detik di mesin
pengembangan — ini bukti bootstrap, bukan jalur cepat.)

Yang belum masuk subset compiler (galat compiler menyebutnya):
`kelas`/medan/metode, closure menangkap variabel dan ayat sebagai
nilai bebas selain pemeriksa `tabayyun`, dan `impor` bersarang
yang relatif terhadap berkas pengimpor (hanya relatif terhadap
program utama). Rincian + angka bootstrap: `docs/keterbatasan.md`.
