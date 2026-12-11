# ke-C — kompiler subset THE ONES ke C99 dan biner native

Langkah keluar bootstrap: program `.ones` dalam subset di bawah ini
diterjemahkan menjadi sumber **C99 mandiri**, lalu dibangun dengan
`cc` menjadi **biner native**. Saat biner itu jalan, tidak ada Python
dan tidak ada interpreter THE ONES yang terlibat — hanya libc.

Lexer dan parser tidak ditulis ulang: `kompilasi.py` memuat
`theones.py` dari root repo lewat `importlib` dan memakai
`lex()`/`Parser`-nya, jadi sintaks yang diterima persis sama dengan
interpreter. Yang baru di sini adalah pemeriksaan subset dan
pembangkit kode C. **Konstruk di luar subset adalah galat kompilasi**
yang menyebut konstruk dan barisnya — tidak pernah diterjemahkan
diam-diam menjadi kode yang salah, dan berkas C tidak ditulis bila
kompilasi gagal.

## Pakai

```sh
# .ones -> C saja
python3 sistem/ke-c/kompilasi.py program.ones -o program.c

# .ones -> C + biner native (cc -std=c99 -O2 -Wall)
python3 sistem/ke-c/kompilasi.py program.ones -o program.c --bangun program
./program

# C ke stdout
python3 sistem/ke-c/kompilasi.py program.ones > program.c

# --bangun tanpa -o: C ditulis ke <binaer>.c
python3 sistem/ke-c/kompilasi.py program.ones --bangun program

# --cetak-niat: biner mencetak "Niat: ..." lebih dulu
python3 sistem/ke-c/kompilasi.py program.ones -o program.c \
    --bangun program --cetak-niat
```

Kode keluar `kompilasi.py`: `0` sukses; `1` berkas tidak terbaca,
galat kompilasi (termasuk konstruk di luar subset), atau `cc` gagal;
`2` cara pakai salah. Biner hasil keluar `0` bila program selesai,
`1` bila galat runtime (pembagian nol, luapan pecahan, teks gabungan
terlalu panjang) — pesan galat ke stderr menyebut baris `.ones`-nya,
dan HISAB yang sudah terkumpul tetap dicetak, seperti interpreter.

Niat tidak dicetak secara bawaan (sama seperti interpreter): ia
tertanam sebagai komentar di kepala berkas C. `--cetak-niat` adalah
pilihan sadar untuk mencetaknya.

## Subset yang didukung

| Konstruk | Bentuk | Di C |
|---|---|---|
| Kepala | `bismillah`, `niat: "..."` | komentar di kepala C (niat opsional dicetak) |
| Struktur | satu `surah`, di dalamnya hanya `ayat utama:` tanpa parameter | `int main(void)` |
| Variabel angka | `amanah x = ...`, `x = ...` | `Pecahan` eksak (lihat bawah) |
| Variabel teks | `amanah nama = "..."`, `nama = ...` | `const char *` |
| Variabel benar | `x = benar` / `salah`, hasil perbandingan/`dan`/`atau`/`tidak`/`tabayyun` | `int` 0/1 |
| Daftar teks | `nikmat = ["...", "..."]` (elemen teks literal saja) | array statis `const char *[]` + panjang |
| Ulangi daftar | `ulangi n dalam nikmat:` (atau literal langsung) | `for` atas array |
| Ulangi hitungan | `ulangi N kali:` (N angka, dievaluasi sekali, dipotong ke bilangan bulat) | `for` |
| Ulangi kondisi | `ulangi selama <kondisi>:` | `while` |
| Berhenti/lanjut | `berhenti`, `lanjut` di dalam ulangi | `break`/`continue` |
| Cabang | `jika <kondisi> maka:` / `selain jika ... maka:` / `selain:` | `if`/`else if`/`else` |
| Cetak | `ucap(...)` nol argumen atau lebih, dipisah spasi | `fputs`/`cetak_pecahan` + newline |
| Gabung teks | `"..." + nama`, `"Rp" + teks(harta)`, teks+angka, angka+teks | `gabung_teks` (kolam statis, lihat batas) |
| Angka ke teks | `teks(x)` untuk angka/teks/benar | `teks_dari_pecahan` dsb. |
| Aritmetika | `+ - * / // %`, tanda `-`, kurung | operasi `Pecahan` eksak |
| Perbandingan | `== != < <= > >=` angka–angka, teks–teks, benar–benar, benar–angka | `pecahan_banding`/`strcmp` |
| Logika | `dan`, `atau`, `tidak`, kondisi angka/teks/benar | `&&`/`||`/`!` dengan kebenaran ala interpreter (angka ≠ 0, teks tidak kosong) |
| Verifikasi | `tabayyun(nama)` pada **amanah teks** | cek teks tidak kosong |
| Catatan | `hisab.catat("...")` (teks apa pun dalam subset) | dikumpulkan, dicetak di akhir sebagai `=== HISAB ===` bernomor |

Aturan tambahan subset (semuanya galat kompilasi bila dilanggar,
bukan perilaku diam-diam):

- `amanah` tidak boleh diubah atau dideklarasikan ulang; daftar
  teks statis tidak bisa ditugaskan ulang. `amanah x: halal = ...`
  diterima: di subset ini tidak ada sumber data haram, jadi syarat
  halal selalu terpenuhi.
- Satu variabel satu jenis tetap (angka/teks/benar/daftar teks)
  sepanjang program.
- Variabel harus terbukti terisi di semua jalur sebelum dipakai
  (analisis definite-assignment sederhana): diisi hanya di satu
  cabang `jika` tanpa `selain`, atau hanya di badan `ulangi`, lalu
  dipakai sesudahnya → galat kompilasi. Di interpreter jalur itu
  galat runtime "belum dideklarasikan"; di sini ditolak lebih awal.
- Nama variabel harus ASCII (menjadi `v_<nama>` di C).
- `tabayyun` hanya bentuk `tabayyun(nama)` pada amanah teks — di
  interpreter artinya "tidak haram dan tidak kosong", dan teks
  amanah literal tidak pernah haram, jadi setara dengan cek tidak
  kosong. Bentuk berpemeriksa `tabayyun(x, pemeriksa)` di luar subset.

### Angka adalah pecahan eksak

Sama seperti interpreter (`Fraction`), angka di C adalah

```c
typedef struct { long long pembilang; long long penyebut; } Pecahan;
```

selalu ternormalisasi (penyebut > 0, FPB = 1). Pembagian bilangan
bulat tetap eksak: `1 / 8` adalah pecahan 1/8, bukan 0.125 kira-kira;
`harta * 1 / 8` untuk waris tidak kehilangan sepeser pun karena
pembulatan. Dicetak sebagai bilangan bulat bila penyebut 1, selain
itu `p/q` — persis format `ucap`/`teks()` interpreter. `//` dan `%`
mengikuti semantik Python (lantai, tanda sisa mengikuti pembagi).
Hasil kali silang dihitung lewat perantara `__int128` bila kompiler
menyediakannya (GCC/Clang), supaya luapan 64-bit terdeteksi sebagai
galat runtime, bukan perilaku tak terdefinisi.

### HISAB native

`hisab.catat(...)` dikumpulkan selama program jalan dan dicetak di
akhir:

```
=== HISAB ===
1. sapa selesai
```

Hanya catatannya. Interpreter menambahkan sufiks waktu dan hash
rantai (`[2026-12-11T... #abc123...]`) serta menulis `hisab.log`
ber-HMAC; **biner native tidak punya rantai hash, tidak menulis
berkas, dan tidak mencetak waktu** — jadi keluaran native dan
interpreter sama persis kecuali sufiks hisab itu. Bila tidak ada
catatan, blok HISAB tidak dicetak (sama seperti interpreter).

## Batas jujur (di luar subset = galat kompilasi)

- **Tidak ada** kamus, kelas/objek/metode, impor modul, ayat
  pembantu/berparameter/bersarang (closure), `kembali`,
  `tawakkal`/`jika_gagal`, pengindeksan `daftar[i]`/`teks[i]`,
  penugasan indeks/medan, atribut selain `hisab.catat`, dan fungsi
  bawaan selain `ucap`/`teks`/`tabayyun`/`hisab.catat` — jadi tidak
  ada jaringan (`ambil_url`), berkas (`baca_berkas`/`tulis_berkas`),
  masukan (`masukan`/`argumen`), data haram/taubat, tanggal, atau
  `panjang()`/`pisah()`/`gabung()` dsb.
- **Satu surah, satu ayat utama.** Pernyataan tingkat surah di luar
  ayat utama ditolak.
- **Teks statis.** Teks literal dan variabel teks adalah
  `const char *`. Hasil gabungan `+` dan `teks(angka)` hidup di
  kolam buffer statis berputar (128 slot × 8192 byte): teks gabungan
  dibatasi 8191 karakter (lebih → galat runtime, bukan terpotong
  diam-diam), dan setelah 128 teks hasil gabungan/`teks()` baru
  dibuat, slot tertua ditimpa — jangan menyimpan lebih dari 128 teks
  hasil gabungan yang masih dipakai bersamaan. Teks literal tidak
  terpengaruh. `hisab.catat` menyalin catatannya, jadi aman dari
  penimpaan kolam.
- **Pecahan 64-bit bisa luap.** Pembilang/penyebut `long long`;
  hasil yang melampaui jangkauan itu adalah galat runtime
  "Pecahan melampaui jangkauan 64-bit" (terdeteksi berkat perantara
  `__int128` di GCC/Clang; di kompiler tanpa `__int128` perantara
  kembali `long long` dan luapan bisa tak terdeteksi). Angka desimal
  literal (`1.5`) ditolak — pakai pecahan eksak `3 / 2`.
- **HISAB native tanpa rantai hash** (lihat di atas): tidak ada
  bukti anti-ubah, tidak ada log persisten.
- Perbandingan teks memakai `strcmp` (urutan byte UTF-8, yang untuk
  teks Unicode sama dengan urutan titik kode Python).

## Bukti

Tiga contoh repo dikompilasi dan dijalankan sebagai biner native,
keluarannya sama dengan interpreter kecuali sufiks hisab:

```sh
python3 sistem/ke-c/kompilasi.py examples/sapa.ones \
    -o /tmp/sapa.c --bangun /tmp/sapa && /tmp/sapa
python3 sistem/ke-c/kompilasi.py examples/refrain.ones \
    -o /tmp/refrain.c --bangun /tmp/refrain && /tmp/refrain
python3 sistem/ke-c/kompilasi.py sistem/contoh/waris-mini.ones \
    -o /tmp/waris-mini.c --bangun /tmp/waris-mini && /tmp/waris-mini
```

Tes otomatis (melewati bagian biner dengan anggun bila `cc` tidak ada):

```sh
python3 tests/test_ke_c.py
```
