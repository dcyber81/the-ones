# Spesifikasi Bahasa THE ONES — v0.3

**Penggagas:** Miftahul Amin (Miftah), 11 Desember 2026.
**Status:** draf hidup — bahasa didefinisikan oleh spesifikasi ini dan
implementasi self-host `selfhost/theones.ones` (interpreter THE ONES
dalam THE ONES); `theones.py` adalah runtime bootstrap-nya (Python,
stdlib saja). Lihat `docs/self-hosting.md`.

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

Sari prinsip Al-Qur'an dipetakan per ranah — akidah, ibadah,
muamalah, akhlak, keluarga/waris, keadilan/kepemimpinan, kisah para
nabi, alam/ilmu, dan akhirat/hisab — dalam `docs/sari-alquran.md`,
lengkap dengan rujukan surah:ayat, wujudnya sebagai fitur/pustaka/
contoh, dan statusnya. Pemetaan itu sari prinsip masyhur untuk
memandu desain bahasa, bukan pengganti tafsir atau fatwa. Fungsi
hadits dalam desain ini — Al-Qur'an sebagai spesifikasi, hadits
sebagai implementasi contoh resmi (Al-Hasyr: 7), sanad sebagai
tabayyun sumber, dan analogi derajat hadits ke status halal/haram —
dijelaskan di `docs/hadits.md`.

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
| kamus   | `{"nama": "Fatimah"}`     | pasangan kunci -> nilai (v0.3)   |
| pecahan | `1/8`, `pecahan(1, 40)`   | pecahan EKSAK, tanpa pembulatan  |
| kosong  | (hasil ayat tanpa kembali)| ketiadaan nilai                  |

Pembagian bilangan bulat/pecahan selalu eksak: `1/8` adalah pecahan
1/8 (bukan 0.125), `1/3 + 1/6` tepat `1/2`. Bentuk desimal hanya
muncul bila salah satu operand desimal, atau diminta sadar dengan
`desimal(x)`. Inilah fondasi hitungan waris/zakat di dalam model:
tidak ada nilai yang hilang karena pembulatan internal (pembayaran
nyata tetap bisa memerlukan pembulatan mata uang di luar model).

Kamus: kunci teks/angka, nilai apa saja. `kamus["kunci"]` membaca,
`kamus["kunci"] = nilai` menulis/menambah, `kunci(kamus)` daftar
kunci, `ada_kunci(kamus, k)` memeriksa, `panjang(kamus)` jumlah
pasangan. Status haram menular dari kunci/nilai di dalamnya.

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
untuk setiap item dalam daftar:   # sama, gaya v0.3
    ...
untuk setiap kunci dalam kamus:   # iterasi kunci kamus
    ...
untuk setiap huruf dalam teks:    # iterasi huruf teks
    ...

berhenti    # keluar dari loop
lanjut      # ke putaran berikutnya
```

## 6. Ayat (fungsi) dan closure

```theones
ayat bagian(harta, pembilang, penyebut):
    kembali harta * pembilang / penyebut

hasil = bagian(120000000, 1, 8)
```

Ayat boleh tanpa parameter (tanpa tanda kurung) dan tanpa `kembali`
(hasilnya `kosong`). Ayat bisa saling memanggil; rekursi diperbolehkan.

Ayat adalah **nilai** (closure): ayat yang didefinisikan di dalam ayat
lain menangkap variabel dari lingkungan definisinya, bisa dikembalikan
dan diteruskan sebagai argumen — mis. sebagai pemeriksa `tabayyun`:

```theones
ayat buat_pengali(faktor):
    ayat kali(x):
        kembali x * faktor
    kembali kali

kali10 = buat_pengali(10)
ucap(kali10(4))    # 40
```

Batas jujur: belum ada class/objek dan jaringan — keduanya roadmap,
bukan fitur saat ini. Interpreter self-host mendukung ayat sebagai
nilai untuk pemeriksa, tetapi belum menangkap variabel (closure
penuh hanya di runtime bootstrap).

## 7. Halal/haram — tipe keamanan

Data dari luar program pada dasarnya belum terverifikasi:

- `masukan("prompt")`, `baca_berkas(jalur)`, `argumen()` — hasilnya
  **selalu haram** (data luar).
- `haram(nilai)` — menandai nilai sebagai haram.
- `tabayyun(x)` — cek label saja: `benar` bila ada dan halal,
  `salah` bila haram/kosong. **Tidak** membuka `taubat()`.
- `tabayyun(x, pemeriksa)` — `pemeriksa` adalah ayat yang menerima
  `x` dan mengembalikan `benar`/`salah`. Bila benar, `x` ditandai
  terverifikasi. Bahasa menegakkan gerbangnya; kebenaran pemeriksaan
  adalah tanggung jawab penulis pemeriksa (seperti sanad: pemeriksa
  harus adil dan teliti — bahasa tidak bisa membuktikan kebenaran
  data untukmu).
- `taubat(x[, konteks])` — sanitasi data haram **yang sudah
  terverifikasi** menjadi halal. Tanpa `tabayyun(x, pemeriksa)`
  sebelumnya, `taubat()` pada data haram ditolak. Konteks sanitasi:
  `"teks"` (bawaan: buang karakter kontrol), `"html"` (escape
  `&<>"'`), `"sql"` (kutip tunggal digandakan, `;` dan `--`
  dibuang), `"shell"` (satu argumen terkutip aman). Sanitasi selalu
  spesifik konteks: hasil untuk sql tidak otomatis aman untuk
  shell/html.
- **`halal()` sudah dihapus.** Tidak ada relabel satu baris:
  satu-satunya jalan haram menjadi halal adalah
  `tabayyun(x, pemeriksa)` lalu `taubat(x)`.

Status haram **menular** lewat operasi, dan status terverifikasi
tidak ikut transformasi (hasil olahan harus diverifikasi ulang).

Data haram **tidak boleh** mengalir ke konteks halal berikut —
interpreter menolak dengan galat:

- `ucap(...)` — menyampaikan ke pengguna,
- `amanah nama: halal = ...` — titipan halal,
- `hisab.catat(...)` — catatan audit,
- `tulis_berkas(...)` — menulis ke berkas.

`amanah` membekukan isinya **mendalam**: daftar/kamus bersarang tidak
bisa diubah lewat alias mana pun (`b = titipan; b[0] = x` ditolak,
`tambah(b, ...)` ditolak).

Berkas data hanya boleh diakses di dalam **sandbox** pohon folder
program; jalur `../` keluar dan jalur absolut ditolak. Pengecualian
sadar: pohon folder berkas yang diberikan pengguna sendiri lewat
argumen baris perintah adalah izin eksplisit untuk dibaca.
`impor` adalah kode pilihan penulis program, jalurnya cukup relatif.

## 8. Fungsi bawaan

| Fungsi             | Keterangan                                              |
|--------------------|---------------------------------------------------------|
| `ucap(...)`        | cetak ke layar; menolak data haram                      |
| `tabayyun(x)`      | cek label → `benar`/`salah` (tidak membuka taubat)      |
| `tabayyun(x, pemeriksa)` | verifikasi dengan ayat pemeriksa; membuka taubat  |
| `taubat(x[, konteks])` | sanitasi terverifikasi → halal (teks/html/sql/shell) |
| `haram(x)`         | tandai status haram                                     |
| `masukan(prompt)`  | baca masukan pengguna (hasil haram)                     |
| `baca_berkas(jalur)` | baca berkas teks di sandbox folder program (hasil haram) |
| `tulis_berkas(jalur, isi[, "tambah"])` | tulis teks di sandbox; isi haram ditolak |
| `argumen()`        | argumen baris perintah sesudah nama program (hasil haram) |
| `panjang(x)`       | panjang teks/daftar/kamus                               |
| `teks(x)`          | ubah nilai menjadi teks                                 |
| `angka(x)`         | ubah nilai menjadi angka                                |
| `tambah(daftar, nilai)` | daftar baru; ditolak untuk daftar amanah beku      |
| `potong(x, awal[, akhir])` | irisan teks/daftar                              |
| `pisah(teks[, pemisah])` | teks → daftar                                     |
| `gabung(daftar[, pemisah])` | daftar → teks                                  |
| `huruf_besar(x)` / `huruf_kecil(x)` | ubah kapitalisasi teks             |
| `rapikan(x)`       | buang spasi awal/akhir teks                             |
| `ganti(teks, lama, baru)` | ganti bagian teks                                |
| `mengandung(x, bagian)` | teks/daftar/kamus mengandung bagian/kunci → benar/salah |
| `kunci(kamus)`     | daftar kunci kamus (v0.3)                               |
| `ada_kunci(kamus, k)` | kamus punya kunci k → benar/salah (v0.3)             |
| `pecahan(p, q)`    | pecahan eksak p/q (v0.3)                                |
| `pembilang(x)` / `penyebut(x)` | bagian pecahan (v0.3)                       |
| `desimal(x)`       | bentuk desimal kira-kira, diminta sadar (v0.3)          |
| `hari_ini()`       | tanggal hari ini, teks `YYYY-MM-DD` (v0.3)              |
| `nama_hari([tanggal])` | nama hari Indonesia (v0.3)                          |
| `format_tanggal(t)` | `2026-12-11` → `11 Desember 2026` (v0.3)               |
| `hisab.catat(x)`   | tambah catatan audit berantai hash                      |
| `hisab.verifikasi()` | periksa rantai hash log hisab → `benar`/`salah`       |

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

## 9. Hisab — jejak audit berantai hash

`hisab.catat("...")` menambahkan catatan dengan **timestamp** dan
**hash berantai** (setiap entri meng-hash entri sebelumnya), ditulis
append-only ke `hisab.log` di folder program (atau jalur
`THEONES_HISAB_LOG`), dan dicetak di akhir program:

```
=== HISAB ===
1. sapa selesai [2026-12-11T12:00:00+07:00 #a1b2c3d4e5f6]
```

Rantai dilanjutkan antarjalan program; mengubah catatan lama
terdeteksi `hisab.verifikasi()`. Ini tamper-evident, bukan
tamper-proof: siapa pun yang bisa menulis berkas log bisa menulis
ulang seluruh rantai — jangkar kepercayaan eksternal (mis. tanda
tangan) belum ada. Interpreter self-host mencetak hisab target
tanpa timestamp/rantai (batas yang dinyatakan).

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

Pesan galat berbahasa Indonesia sederhana, menyebut nomor baris,
disertai padanan Inggris singkat dan petunjuk perbaikan bila ada
(dwibahasa sejak v0.3), misalnya:

```
Galat: Baris 6: Variabel 'namaa' belum dideklarasikan
  EN: Line 6: Variable 'namaa' is not declared yet
  Petunjuk: Maksudmu 'nama'? Periksa ejaannya
```

Program yang tidak dibuka `bismillah` atau tanpa `niat` ditolak sebelum
satu pernyataan pun berjalan.

## 13. Kata kunci

`bismillah` `niat` `surah` `ayat` `jika` `maka` `selain` `ulangi` `kali`
`selama` `dalam` `amanah` `kembali` `tawakkal` `jika_gagal` `berhenti`
`lanjut` `benar` `salah` `dan` `atau` `tidak` `halal` `tafsir` `impor`
`untuk` `setiap`

## 14. Contoh program

Lihat folder `examples/`:

- `sapa.ones` — salam pertama, amanah, tabayyun, hisab.
- `waris.ones` — pembagian waris pecahan An-Nisa.
- `refrain.ones` — pengulangan refrain Ar-Rahman atas daftar nikmat.
- `amanah.ones` — data haram, tabayyun, taubat, tawakkal, hisab.
- `belajar-01..04.ones` — pelajaran pemula (lihat `docs/belajar.md`).
- `impor-utama.ones` + `modul-salam.ones` — impor antar-surah.
- `kamus.ones`, `untuk-setiap.ones`, `zakat.ones` — fitur v0.3 + pustaka.
- `muamalah.ones` — akad ridha, indikasi riba pinjaman, utang dicatat
  dan disaksikan, timbangan adil, bagi hasil eksak.
- `ibadah.ones` — shalat/rakaat, qada dan fidyah puasa, kafarat,
  checklist manasik haji.
- `manajemen-yusuf.ones` — pola surah Yusuf: 47-49, simpan masa lapang
  untuk masa sulit dengan benih amanah terjaga.
- `../kerja/audit-minerva.ones` — alur kerja audit sungguhan.

## 15. Pustaka standar (v0.3)

Modul `.ones` di `pustaka/`, dipakai dengan `impor`:

- `matematika.ones` — `faktorial`, `prima`, `fpb`, `kpk`, `pangkat`, `mutlak`.
- `teks.ones` — `balik_teks`, `kapital_awal`, `hitung_kata`,
  `ulangi_teks`, `judul`.
- `zakat.ones` — `nisab_mal`, `zakat_mal`, `zakat_pertanian`,
  `zakat_fitrah`. Pecahan eksak. Angka-angkanya dari hadits, bukan
  teks Al-Qur'an: zakat mal 1/40 (rubu' al-'usyur; surat Abu Bakar
  kepada Anas, riwayat Bukhari, Kitab Zakat) di atas nisab 20 dinar
  emas (riwayat Abu Dawud dan Tirmidzi dari Ali bin Abi Thalib) yang
  dikonversi masyhur menjadi 85 gram emas — "85 gram" adalah hasil
  konversi 20 dinar, bukan bunyi teks hadits. Pertanian 1/10 untuk
  yang diairi hujan/sungai dan 1/20 untuk yang diairi dengan usaha
  (riwayat Bukhari dari Ibnu Umar), nisab 5 wasaq (riwayat
  Bukhari-Muslim dari Abu Sa'id al-Khudri) yang dalam model
  dikonversi ±653 kg — konversi wasaq ke kilogram bergantung jenis
  hasil dan takaran setempat. Fitrah 1 sha' per jiwa (riwayat
  Bukhari-Muslim dari Ibnu Umar), dalam model dikonversi 5/2 kg.
  Haul, jenis harta, dan rincian mazhab di luar model sederhana ini;
  alat belajar, bukan fatwa.
- `waris.ones` — `hitung_waris(harta, ada_istri, ada_suami, ada_ibu,
  ada_ayah, anak_laki, anak_perempuan)` → kamus bagian. Cakupan
  sederhana An-Nisa 4:11-12; belum 'aul/radd/saudara. Alat belajar,
  bukan fatwa.
- `muamalah.ones` — `akad_jual_beli`/`akad_jelas` (ridha kedua pihak,
  An-Nisa: 29), `tambahan_pinjaman`/`indikasi_riba_pinjaman`
  (Al-Baqarah: 275), `catat_utang`/`tambah_saksi`/`bayar_utang`
  (Al-Baqarah: 282), `timbangan_adil` (Al-Mutaffifin: 1-3),
  `bagi_hasil` pecahan eksak. `indikasi_riba_pinjaman` hanya
  menandai tambahan yang disyaratkan atas pinjaman untuk diperiksa
  (prinsip larangan riba Al-Baqarah: 275) — bukan vonis riba atas
  suatu akad nyata, yang bergantung pada bentuk akadnya. Alat
  catat/periksa belajar, bukan fatwa.
- `ibadah.ones` — `nama_shalat`/`rakaat_shalat`/`total_rakaat_fardhu`:
  kewajiban shalat pada waktunya dari Al-Qur'an (An-Nisa: 103),
  jumlah rakaat fardhu (Subuh 2, Dzuhur 4, Ashar 4, Maghrib 3,
  Isya 4) dari sunnah/hadits (antara lain riwayat Bukhari-Muslim
  dari Aisyah tentang penetapan rakaat, dan perintah "shalatlah
  sebagaimana kalian melihatku shalat", riwayat Bukhari dari Malik
  bin al-Huwairits). `qada_puasa`/`fidyah_puasa`
  (Al-Baqarah: 183-185; fidyah memberi makan miskin disebut pada
  ayat 184, kadar dan siapa yang wajib membayarnya rincian fiqh
  yang berbeda antarpendapat — karena itu biaya parameter terbuka).
  `kafarat_sumpah_makan`/`kafarat_sumpah_puasa` (Al-Ma'idah: 89:
  memberi makan sepuluh miskin, memberi pakaian, atau memerdekakan
  budak; bila tidak mampu, puasa tiga hari).
  `urutan_kafarat_zhihar`/`kafarat_zhihar_makan`
  (Al-Mujadilah: 3-4, berurutan: memerdekakan budak, lalu puasa dua
  bulan berturut-turut bila tidak mampu, lalu memberi makan enam
  puluh miskin bila tidak mampu), `manasik_haji` checklist garis
  besar (kewajiban haji bagi yang mampu, Ali Imran: 97; urutan
  manasik rinci dari sunnah). Parameter biaya terbuka; bukan fatwa.
