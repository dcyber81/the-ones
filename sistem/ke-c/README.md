# ke-C — kompiler subset THE ONES ke C99 dan biner native

Langkah keluar bootstrap: program `.ones` dalam subset di bawah ini
diterjemahkan menjadi sumber **C99 mandiri**, lalu dibangun dengan
`cc` menjadi **biner native**. Saat biner itu jalan, tidak ada Python
dan tidak ada interpreter THE ONES yang terlibat — hanya libc.

Lexer dan parser tidak ditulis ulang: `kompilasi.py` memuat
`theones.py` dari root repo lewat `importlib` dan memakai
`lex()`/`Parser`-nya, jadi sintaks yang diterima persis sama dengan
interpreter. Yang baru di sini adalah penyimpulan jenis tanda tangan
ayat pengguna, pemeriksaan subset, dan pembangkit kode C. **Konstruk
di luar subset adalah galat kompilasi** yang menyebut konstruk dan
barisnya — tidak pernah diterjemahkan diam-diam menjadi kode yang
salah, dan berkas C tidak ditulis bila kompilasi gagal.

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
`1` bila galat runtime (pembagian nol, luapan pecahan, indeks di luar
jangkauan, kunci kamus hilang, wadah amanah beku diubah, rekursi
terlalu dalam, teks gabungan terlalu panjang) — pesan galat ke stderr
menyebut baris `.ones`-nya, dan HISAB yang sudah terkumpul tetap
dicetak, seperti interpreter.

Niat tidak dicetak secara bawaan (sama seperti interpreter): ia
tertanam sebagai komentar di kepala berkas C. `--cetak-niat` adalah
pilihan sadar untuk mencetaknya.

## Subset yang didukung

| Konstruk | Bentuk | Di C |
|---|---|---|
| Kepala | `bismillah`, `niat: "..."` | komentar di kepala C (niat opsional dicetak) |
| Struktur | satu `surah`, isinya ayat-ayat tingkat surah | satu fungsi C per ayat |
| Ayat pengguna | `ayat fib(n): ... kembali ...`, rekursi dan saling panggil, parameter dan nilai kembali angka/teks/benar/daftar/kamus, atau tanpa nilai kembali | fungsi `static` + prototipe; jenis parameter/kembali disimpulkan (lihat bawah) |
| Ayat utama | `ayat utama:` tanpa parameter, boleh `kembali` | `ayat_utama()` dipanggil `main()` |
| Variabel angka | `amanah x = ...`, `x = ...` | `Pecahan` eksak (lihat bawah) |
| Variabel teks | `amanah nama = "..."`, `nama = ...` | `const char *` |
| Variabel benar | `x = benar` / `salah`, hasil perbandingan/`dan`/`atau`/`tidak`/`tabayyun` | `int` 0/1 |
| Daftar angka | `d = [10, 20, 1/2]`, `d[i]`, `d[-1]`, `d[i] = ...`, `panjang(d)`, `tambah(d, x)`, `d + [3]`, `ulangi x dalam d:` | header heap `DaftarAngka` (alias berbagi isi, `tambah` menyalin) |
| Daftar teks | `teman = ["Aisyah", "Maryam"]`, indeks/tugas indeks/`panjang`/`tambah`/`+`/`ulangi ... dalam` sama seperti daftar angka | struct `DaftarTeks` (array heap) |
| Kamus sederhana | `k = {"umur": 10}`, `k["umur"]`, `k["skor"] = 1/2` (kunci baru atau menimpa), `panjang(k)`, `ulangi kunci dalam k:`, mulai dari `{}` | header heap `Kamus`, kunci teks disalin, urutan masuk dipertahankan |
| Ulangi hitungan | `ulangi N kali:` (N bilangan bulat, dievaluasi sekali) | `for` |
| Ulangi kondisi | `ulangi selama <kondisi>:` | `while` (kondisi dievaluasi tiap putaran) |
| Berhenti/lanjut | `berhenti`, `lanjut` di dalam ulangi | `break`/`continue` |
| Cabang | `jika <kondisi> maka:` / `selain jika ... maka:` / `selain:` | `if`/`else` bersarang (kondisi cabang berikutnya hanya dievaluasi bila sebelumnya salah) |
| Cetak | `ucap(...)` nol argumen atau lebih, termasuk daftar/kamus (`[1, 1/2]`, `{'umur': 10}`) | `fputs`/`cetak_pecahan` + newline |
| Gabung teks | `"..." + nama`, `"Rp" + teks(harta)`, teks+angka/daftar/kamus | `gabung_teks` (kolam statis, lihat batas) |
| Ke teks / panjang | `teks(x)` untuk angka/teks/benar/daftar/kamus; `panjang(x)` untuk teks (titik kode UTF-8)/daftar/kamus | `teks_dari_*`, `panjang_teks`, medan panjang wadah |
| Aritmetika | `+ - * / // %`, tanda `-`, kurung | operasi `Pecahan` eksak |
| Perbandingan | `== != < <= > >=` angka–angka, teks–teks, benar–benar, benar–angka | `pecahan_banding`/`strcmp` |
| Logika | `dan`, `atau`, `tidak`, kondisi angka/teks/benar/daftar/kamus | `&&`/`||`/`!` hubung-singkat, kebenaran ala interpreter (angka ≠ 0, teks/wadah tidak kosong) |
| Verifikasi | `tabayyun(nama)` pada **amanah teks** | cek teks tidak kosong |
| Catatan | `hisab.catat("...")` (teks apa pun dalam subset, juga dari ayat pengguna) | dikumpulkan, dicetak di akhir sebagai `=== HISAB ===` bernomor |

Aturan tambahan subset (semuanya galat kompilasi bila dilanggar,
bukan perilaku diam-diam):

- **Satu jenis tetap.** Satu variabel, satu daftar, satu kamus, satu
  parameter, dan satu nilai kembali ayat masing-masing berjenis satu
  sepanjang program: daftar homogen (angka semua atau teks semua),
  kamus berkunci teks dengan nilai homogen (angka semua, teks semua,
  atau benar semua). `benar` yang disimpan sebagai angka ditolak
  (akan tercetak `1`, bukan `benar`); koersi benar→angka hanya di
  aritmetika/perbandingan/indeks, tempat hasilnya sama dengan
  interpreter.
- **Jenis ayat disimpulkan.** Jenis parameter dan nilai kembali
  tidak ditulis di sumber, jadi kompiler menyimpulkannya dari
  pemakaian di badan ayat dan dari tempat pemanggilan, diulang
  sampai titik tetap (rekursi dan saling panggil terbawa). Parameter
  yang jenisnya tidak tersimpulkan (tidak terpakai, hanya jadi
  kondisi, hanya `panjang()`-nya yang diambil, dsb.) dianggap
  angka; pemanggilan dengan jenis lain ditolak menyebut jenisnya.
  Daftar kosong `[]` dianggap daftar angka kecuali konteksnya
  menentukan lain (`tambah([], "a")`, ditugaskan ke variabel daftar
  teks, dikembalikan dari ayat daftar teks); kamus kosong `{}`
  jenis nilainya ditentukan penugasan kunci pertama.
- **Kembali harus jelas.** Ayat bernilai harus `kembali` bernilai di
  semua jalur yang terbukti (akhiri dengan `kembali`, atau
  `jika`/`selain` yang semuanya kembali); mencampur `kembali`
  bernilai dan `kembali` kosong ditolak, dan ayat tanpa nilai
  kembali tidak bisa dipakai sebagai nilai. Di interpreter ketiganya
  menghasilkan `kosong`, yang tidak ada padanannya di subset.
- `amanah` tidak boleh diubah atau dideklarasikan ulang.
  `amanah x: halal = ...` diterima: di subset ini tidak ada sumber
  data haram, jadi syarat halal selalu terpenuhi. Amanah daftar/
  kamus adalah **salinan beku**: aslinya tetap bisa diubah,
  titipannya menolak `tambah()` dan tugas indeks — termasuk lewat
  alias dan lewat parameter ayat (penanda beku runtime), seperti
  interpreter.
- Alias wadah berbagi isi seperti interpreter: `b = a` lalu
  `b[0] = 99` terlihat di `a`; `tambah(a, x)` membuat daftar baru
  dan `a` tidak berubah. Mengulang wadah memotret panjangnya di
  awal: menugaskan ulang variabel wadah atau menambah kunci kamus
  di badan ulangi tidak mengubah yang sedang diulang.
- Variabel harus terbukti terisi di semua jalur sebelum dipakai
  (analisis definite-assignment sederhana): diisi hanya di satu
  cabang `jika` tanpa `selain`, atau hanya di badan `ulangi`, lalu
  dipakai sesudahnya → galat kompilasi. Di interpreter jalur itu
  galat runtime "belum dideklarasikan"; di sini ditolak lebih awal.
- Nama variabel, parameter, dan ayat harus ASCII (menjadi `v_<nama>`
  / `ayat_<nama>` di C), dan nama variabel/parameter tidak boleh
  sama dengan nama ayat. Ayat tidak boleh bernama fungsi bawaan
  subset (`ucap`, `teks`, `panjang`, `tambah`, `tabayyun`, `hisab`).
- Urutan evaluasi kiri-ke-kanan seperti interpreter: panggilan ayat
  dan pengindeksan diangkat menjadi pernyataan sementara sebelum
  pernyataan saat ini, kondisi `selain jika` dan `ulangi selama`
  dievaluasi tepat pada waktunya, dan `dan`/`atau` hubung-singkat.
  Satu pengecualian sempit: di operand kanan `dan`/`atau`, urutan
  argumen panggilan yang bersarang di dalamnya mengikuti C (tidak
  ditentukan).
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
itu `p/q` — persis format `ucap`/`teks()` interpreter, termasuk di
dalam daftar/kamus. `//` dan `%` mengikuti semantik Python (lantai,
tanda sisa mengikuti pembagi). Hasil kali silang dihitung lewat
perantara `__int128` bila kompiler menyediakannya (GCC/Clang),
supaya luapan 64-bit terdeteksi sebagai galat runtime, bukan
perilaku tak terdefinisi.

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

- **Tidak ada** kelas/objek/metode, impor modul, ayat bersarang
  (closure) atau ayat sebagai nilai, variabel global tingkat surah,
  `tawakkal`/`jika_gagal`, penugasan medan, atribut selain
  `hisab.catat`, pengindeksan teks `teks[i]`, mengulang huruf teks,
  perbandingan daftar/kamus (interpreter juga menolaknya), dan
  fungsi bawaan selain `ucap`/`teks`/`panjang`/`tambah`/`tabayyun`/
  `hisab.catat` — jadi tidak ada jaringan (`ambil_url`), berkas
  (`baca_berkas`/`tulis_berkas`), masukan (`masukan`/`argumen`),
  data haram/taubat, tanggal, atau `pisah()`/`gabung()`/`kunci()`/
  `ada_kunci()`/`mengandung()` dsb.
- **Wadah sederhana saja.** Daftar/kamus bersarang, daftar/kamus
  campuran jenis, daftar benar, dan kamus berkunci angka/benar di
  luar subset. Kamus kosong yang dibaca sebelum jenis nilainya
  ditentukan penugasan kunci juga ditolak.
- **Satu surah.** Pernyataan tingkat surah di luar ayat ditolak;
  ayat pengguna hanya membaca parameter dan variabel lokalnya
  sendiri (tanpa tangkapan closure/global).
- **Teks statis.** Teks literal dan variabel teks adalah
  `const char *`. Hasil gabungan `+`, `teks(...)`, dan format
  daftar/kamus hidup di kolam buffer statis berputar (128 slot ×
  8192 byte): teks hasil dibatasi 8191 karakter (lebih → galat
  runtime, bukan terpotong diam-diam), dan setelah 128 teks hasil
  baru dibuat, slot tertua ditimpa — jangan menyimpan lebih dari 128
  teks hasil yang masih dipakai bersamaan. Teks literal tidak
  terpengaruh; kunci dan nilai teks kamus serta elemen daftar teks
  disalin ke heap, jadi aman dari penimpaan kolam. `hisab.catat`
  juga menyalin catatannya.
- **Memori wadah tidak dibebaskan.** Daftar/kamus dialokasikan di
  heap dan hidup selama program berjalan (tidak ada GC/pembebasan);
  program yang membuat wadah tanpa henti di dalam ulangi akan
  menumpuk memori sampai program selesai.
- **Pecahan 64-bit bisa luap.** Pembilang/penyebut `long long`;
  hasil yang melampaui jangkauan itu adalah galat runtime
  "Pecahan melampaui jangkauan 64-bit" (terdeteksi berkat perantara
  `__int128` di GCC/Clang; di kompiler tanpa `__int128` perantara
  kembali `long long` dan luapan bisa tak terdeteksi). Angka desimal
  literal (`1.5`) ditolak — pakai pecahan eksak `3 / 2`. Indeks
  daftar dan jumlah `ulangi ... kali` harus bilangan bulat;
  pecahan seperti `3/2` ditolak runtime, seperti interpreter.
- **Rekursi dibatasi 10.000** panggilan ayat bersarang (sama dengan
  bawaan interpreter); melewatinya adalah galat runtime berbaris,
  bukan segfault. `cc` mungkin memberi peringatan
  `-Winfinite-recursion` untuk ayat yang jelas tidak pernah kembali;
  binernya tetap dibangun dan batas rekursi menghentikannya.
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

Ayat pengguna rekursif: program fib berikut sebagai biner native
mencetak `fib(20) = 6765`, identik dengan interpreter (tes otomatis
membandingkan keluarannya utuh):

```ones
bismillah
niat: "fibonacci rekursif native"

surah Fib:
    ayat fib(n):
        jika n < 2 maka:
            kembali n
        kembali fib(n - 1) + fib(n - 2)

    ayat utama:
        ucap("fib(20) = " + teks(fib(20)))
        hisab.catat("fib selesai")
```

Tes otomatis (melewati bagian biner dengan anggun bila `cc` tidak ada;
program daftar/kamus/fungsi dibandingkan utuh dengan interpreter):

```sh
python3 tests/test_ke_c.py
```
