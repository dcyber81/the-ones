# Konformansi antarjalur eksekusi THE ONES

THE ONES punya beberapa jalur eksekusi. Risiko stabilitasnya bukan
kekurangan fitur, melainkan **semantik yang menyimpang antarjalur**:
program yang sama berperilaku beda tergantung cara menjalankannya.
Suite `tests/test_konformansi.py` menjaga itu: satu korpus program
dijalankan lewat setiap jalur yang mendukungnya, keluarannya
dinormalkan (banner niat VM, timestamp+hash hisab, entri hisab milik
VM sendiri dibuang; isi hisab program tetap dibandingkan), lalu
di-diff terhadap jalur bootstrap sebagai acuan. Divergensi =
kegagalan tes yang menyebut jalurnya.

Jalankan: `python3 tests/test_konformansi.py` (juga jalan di CI
lewat pola `tests/test_*.py`).

## Matriks subset per jalur

| Kemampuan | bootstrap `theones.py` | self-host `selfhost/theones.ones` | VM `sistem/vm-standalone` | native `sistem/ke-c` |
|---|---|---|---|---|
| Bahasa inti (jika/ulangi/ayat/pecahan eksak) | ya | ya | subset compiler | subset compiler |
| Ayat pengguna rekursif (parameter/kembali) | ya | ya | subset compiler | ya (jenis disimpulkan, tanpa closure) |
| Daftar angka/teks (indeks, `panjang`, `tambah`) | ya | ya | tidak | ya (homogen, tanpa bersarang) |
| `amanah` beku + alias ditolak | ya | ya (penanda beku pada nilai) | amanah variabel | amanah variabel |
| Gerbang taint `tabayyun(x, pemeriksa)` + `taubat` | ya | ya | opcode HARAM/TAUBAT/TABAYYUN | tabayyun amanah teks |
| Kamus, `untuk setiap`, impor pustaka | ya | ya | tidak | kamus kunci teks nilai homogen + `untuk setiap` daftar/kamus; impor tidak |
| Closure menangkap variabel | ya | ya | tidak | tidak |
| Kelas, jaringan, berkas | ya (v0.5) | sebagian | tidak | tidak |
| Hisab | rantai hash + timestamp | dicetak, tanpa rantai | entri VM + program | dicetak, tanpa rantai |
| Butuh Python saat runtime | ya | ya (bootstrap menjalankan self-host) | ya (satu berkas Python) | **tidak** (biner ELF libc) |

Kasus di luar subset suatu jalur dinyatakan eksplisit di matriks
`jalur` tiap kasus dalam tes — bukan diam-diam dilewati. Menambah
kemampuan ke suatu jalur berarti menambah kasusnya ke korpus.

## Korpus saat ini

Contoh: `sapa`, `refrain`, `waris-mini` (keempat jalur), `zakat`,
`kamus` (bootstrap+self-host). Kasus semantik buatan: pecahan eksak,
amanah beku, amanah alias, gerbang taint, loop+jika, closure.

## Divergensi yang pernah ditangkap suite ini

- **Amanah alias di self-host** (11 Des 2026): `alias = titipan`
  lalu `alias[0] = 99` di bootstrap ditolak galat, di self-host
  diam-diam tidak berpengaruh tanpa galat (semantik fungsional
  menyembunyikan pelanggaran). Diperbaiki: nilai daftar/kamus amanah
  membawa penanda beku mendalam; tugas indeks dan `tambah()` atas
  nilai beku ditolak — perilaku kini sama di kedua jalur.

## Konsistensi dokumentasi

`alat/cek_docs.py` (jalan di CI) memeriksa README/SPEC/CHANGELOG/
docs/keterbatasan.md melawan kode: versi badge == `VERSI`
interpreter, jalur di Struktur repo dan roadmap tercentang benar-
benar ada, tautan Markdown tidak putus, setiap kata kunci
interpreter terdokumentasi di SPEC, disclaimer batas tetap ada.
Klaim di dokumen yang tidak punya wujud di kode = CI merah.
