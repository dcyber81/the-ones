# Spesifikasi Bahasa THE ONES — v0.2

**Penggagas:** Miftahul Amin (Miftah), 11 Desember 2026.
**Status:** draf hidup — interpreter referensi `theones.py` (Python, stdlib saja).

## 1. Filosofi

Al-Qur'an adalah petunjuk bagi umat manusia sampai akhir zaman. Bila ia
memandu cara manusia hidup, ia juga bisa memandu cara manusia menulis
instruksi bagi mesin. THE ONES adalah bahasa pemrograman yang dibangun dari
prinsip-prinsip itu — bukan tempelan istilah Arab pada bahasa yang sudah ada,
melainkan aturan bahasa yang lahir dari konsep Qur'ani:

- **Niat sebelum amal.** Program tanpa niat yang dinyatakan tidak boleh berjalan.
- **Tabayyun sebelum percaya.** Verifikasi adalah fungsi bawaan bahasa, bukan library.
- **Halal/haram sebagai tipe keamanan.** Data yang belum terverifikasi berstatus
  *haram* dan secara mekanis tidak bisa mengalir ke konteks halal.
- **Amanah tidak diubah.** Titipan dijaga oleh bahasa, bukan oleh kedisiplinan semata.
- **Hisab selalu tercatat.** Operasi penting meninggalkan jejak audit.
- **Tawakkal setelah ikhtiar.** Galat ditangani dengan usaha, lalu diserahkan
  dengan anggun — bukan crash.

Nama **THE ONES** diambil dari Al-Ikhlas: *"Qul huwallahu ahad"* —
Katakanlah: Dialah Allah Yang Maha Esa.

## 2. Struktur program

Sebuah program THE ONES terdiri dari, secara berurutan:

1. **`bismillah`** — wajib, baris pertama.
2. **`niat: "..."`** — wajib. Program tanpa niat ditolak berjalan.
3. Satu atau lebih **`surah`** — modul/program. Di dalam surah ada
   **`ayat`** (fungsi) dan pernyataan tingkat surah.

Pernyataan tingkat surah dijalankan berurutan; sesudah itu ayat bernama
**`utama`** (bila ada) dipanggil sebagai titik masuk.

```theones
bismillah
niat: "menyapa dengan baik"

surah Sapa:
    ayat utama:
        amanah nama = "Miftah"
        ucap("Assalamualaikum, " + nama)
```

Blok ditandai indentasi (seperti Python). Komentar diawali `#`.
Komentar dokumentasi diawali `tafsir:`.

## 3. Tipe data

| Tipe    | Contoh                    | Keterangan                       |
|---------|---------------------------|----------------------------------|
| angka   | `42`, `3.14`              | bilangan bulat dan desimal       |
| teks    | `"Assalamualaikum"`       | string, kutip ganda/tunggal      |
| benar/salah | `benar`, `salah`      | boolean                          |
| daftar  | `[1, 2, 3]`, `["a", "b"]`| list, boleh multi-baris          |
| kosong  | (hasil ayat tanpa kembali)| ketiadaan nilai                  |

Setiap nilai juga membawa status **halal** (bawaan) atau **haram**
(belum terverifikasi) — lihat §7.

## 4. Variabel dan amanah

```theones
x = 10                 # variabel biasa, bisa diubah
amanah nama = "Miftah" # amanah: tidak boleh diubah lagi
amanah pesan: halal = bersih   # amanah halal: menolak data haram
```

Menetapkan ulang variabel `amanah` adalah galat. Amanah dengan penanda
`: halal` juga menolak nilai berstatus haram.

## 5. Kendali alur

```theones
jika kondisi maka:
    ...
selain jika kondisi_lain maka:
    ...
selain:
    ...

ulangi 5 kali:              # pengulangan tetap (refrain Ar-Rahman)
    ...
ulangi selama kondisi:      # pengulangan bersyarat
    ...
ulangi item dalam daftar:   # iterasi daftar
    ...

berhenti    # keluar dari loop
lanjut      # ke putaran berikutnya
```

## 6. Ayat (fungsi)

```theones
ayat bagian(harta, pembilang, penyebut):
    kembali harta * pembilang / penyebut

hasil = bagian(120000000, 1, 8)
```

Ayat boleh tanpa parameter (tanpa tanda kurung) dan tanpa `kembali`
(hasilnya `kosong`). Ayat bisa saling memanggil; rekursi diperbolehkan.

## 7. Halal/haram — tipe keamanan

Data dari luar program pada dasarnya belum terverifikasi:

- `masukan("prompt")` — membaca masukan pengguna; hasilnya **selalu haram**.
- `haram(nilai)` — menandai nilai sebagai haram.
- `halal(nilai)` — menandai nilai dari sumber terpercaya sebagai halal.
- `taubat(nilai)` — membersihkan (sanitasi) nilai haram menjadi halal.
  Untuk teks, karakter berbahaya `<>"'\`` dibuang.
- `tabayyun(nilai)` — verifikasi: menghasilkan `benar` bila nilai ada dan
  halal; `salah` bila haram atau kosong.

Status haram **menular** lewat operasi: hasil hitungan/indeks/gabungan yang
melibatkan data haram ikut berstatus haram.

Data haram **tidak boleh** mengalir ke konteks halal berikut — interpreter
menolak dengan galat:

- `ucap(...)` — menyampaikan ke pengguna,
- `amanah nama: halal = ...` — titipan halal,
- `hisab.catat(...)` — catatan audit.

Jalan keluarnya selalu sama: verifikasi (`tabayyun`), lalu bersihkan
(`taubat`). Lihat `examples/amanah.ones`.

## 8. Fungsi bawaan

| Fungsi             | Keterangan                                              |
|--------------------|---------------------------------------------------------|
| `ucap(...)`        | cetak ke layar; menolak data haram                      |
| `tabayyun(x)`      | verifikasi nilai → `benar`/`salah`                      |
| `taubat(x)`        | sanitasi data haram → halal                             |
| `halal(x)`/`haram(x)` | tandai status nilai                                  |
| `masukan(prompt)`  | baca masukan pengguna (hasil haram)                     |
| `baca_berkas(jalur)` | baca berkas teks relatif thd. program (hasil haram)   |
| `panjang(x)`       | panjang teks/daftar                                     |
| `teks(x)`          | ubah nilai menjadi teks                                 |
| `angka(x)`         | ubah nilai menjadi angka                                |
| `tambah(daftar, nilai)` | daftar baru dengan nilai di akhir (asli utuh)      |
| `potong(x, awal[, akhir])` | irisan teks/daftar                           |
| `pisah(teks[, pemisah])` | teks → daftar                                   |
| `gabung(daftar[, pemisah])` | daftar → teks                                |
| `huruf_besar(x)` / `huruf_kecil(x)` | ubah kapitalisasi teks             |
| `rapikan(x)`       | buang spasi awal/akhir teks                             |
| `ganti(teks, lama, baru)` | ganti bagian teks                                |
| `mengandung(x, bagian)` | teks/daftar mengandung bagian → benar/salah        |
| `hisab.catat(x)`   | tambah catatan audit; dicetak di akhir program          |

Semua fungsi di atas meneruskan status haram: hasil operasi yang
melibatkan data haram ikut berstatus haram.

### Impor antar-surah (v0.2)

```theones
surah Utama:
    impor "modul-salam.ones"
    ayat utama:
        ucap(salam("Miftah"))
```

`impor "berkas.ones"` (di dalam surah, jalur relatif terhadap program)
memuat berkas THE ONES lain: ayat-ayatnya didaftarkan dan bisa dipanggil,
pernyataan tingkat surahnya dijalankan, tetapi ayat `utama` modul tidak
dipanggil. Impor berputar/berulang dan nama ayat yang bentrok ditolak.
Lihat `examples/impor-utama.ones` + `examples/modul-salam.ones`.

## 9. Hisab — jejak audit

`hisab.catat("...")` menambahkan catatan ke jejak audit. Di akhir program,
bila ada catatan, interpreter mencetaknya:

```
=== HISAB ===
1. sapa selesai
```

Semua tercatat dan bisa diaudit ulang — termasuk oleh diri sendiri.

## 10. Tawakkal — penanganan galat

```theones
tawakkal:
    ucap(1 / 0)
jika_gagal galat:
    ucap("tertangkap: " + galat)
ucap("program lanjut")
```

Blok `tawakkal` menjalankan isinya; bila terjadi galat, blok `jika_gagal`
(bila ada) dijalankan dengan pesan galat terikat pada variabel yang
disebutkan. Tanpa `jika_gagal`, galat dilaporkan dengan anggun dan program
berlanjut. Ikhtiar dulu, lalu serahkan.

## 11. Operator

- Hitung: `+  -  *  /  //  %` (`+` juga menggabung teks dan daftar)
- Banding: `==  !=  <  <=  >  >=`
- Logika: `dan`, `atau`, `tidak`
- Indeks: `daftar[0]`, `teks[0]`
- Urutan prioritas: `tidak`/negatif > `* / // %` > `+ -` > banding > `dan` > `atau`

## 12. Galat

Pesan galat berbahasa Indonesia dan menyebut nomor baris, misalnya:

```
Galat: Baris 18: Data haram tidak boleh diucapkan. Verifikasi dengan
tabayyun() dan bersihkan dengan taubat() dulu
```

Program yang tidak dibuka `bismillah` atau tanpa `niat` ditolak sebelum
satu pernyataan pun berjalan.

## 13. Kata kunci

`bismillah` `niat` `surah` `ayat` `jika` `maka` `selain` `ulangi` `kali`
`selama` `dalam` `amanah` `kembali` `tawakkal` `jika_gagal` `berhenti`
`lanjut` `benar` `salah` `dan` `atau` `tidak` `halal` `tafsir` `impor`

## 14. Contoh program

Lihat folder `examples/`:

- `sapa.ones` — salam pertama, amanah, tabayyun, hisab.
- `waris.ones` — pembagian waris pecahan An-Nisa.
- `refrain.ones` — pengulangan refrain Ar-Rahman atas daftar nikmat.
- `amanah.ones` — data haram, tabayyun, taubat, tawakkal, hisab.
- `belajar-01..03.ones` — pelajaran pemula (lihat `docs/belajar.md`).
- `impor-utama.ones` + `modul-salam.ones` — impor antar-surah.
- `../kerja/audit-minerva.ones` — alur kerja audit sungguhan.
