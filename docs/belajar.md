# Belajar THE ONES — untuk pemula dan anak-anak Muslim

Assalamualaikum! THE ONES adalah bahasa pemrograman yang dibangun dari
prinsip-prinsip Al-Qur'an. Di bahasa ini, program dimulai dengan
`bismillah`, harus menyatakan `niat` (hadits "sesungguhnya amal itu
tergantung niatnya", riwayat Bukhari-Muslim dari Umar bin Khattab),
dan diajarkan untuk memeriksa kabar sebelum percaya (`tabayyun`,
Al-Hujurat: 6) — prinsipnya dari Al-Qur'an dan hadits, wujudnya
sebagai aturan bahasa adalah rancangan THE ONES.

## Persiapan

Kamu hanya butuh **Python 3** (gratis, dari python.org) dan repo ini.
Tidak ada yang perlu di-install lagi. Dari folder repo, jalankan:

```bash
python3 theones.py examples/belajar-01.ones
```

## Pelajaran 1 — Salam pertama

```theones
bismillah
niat: "belajar program pertama"

surah BelajarSatu:
    ayat utama:
        ucap("Assalamualaikum!")
        nama = "Fatimah"
        ucap("Namaku " + nama)
        amanah cita_cita = "hafizah dan programmer"
        ucap("Cita-citaku: " + cita_cita)
```

Yang perlu diingat:

- **`bismillah`** — setiap program dibuka dengannya. Wajib.
- **`niat: "..."`** — tujuan programmu. Program tanpa niat menolak berjalan.
- **`surah`** — wadah program; **`ayat utama`** — tempat program mulai.
- **`ucap(...)`** — menampilkan teks ke layar.
- **Variabel** (`nama = "Fatimah"`) — kotak penyimpan nilai, boleh diganti.
- **`amanah`** — titipan: sekali disimpan, tidak boleh diubah lagi.
  Coba ubah `cita_cita` setelahnya — program akan menolak. Itulah amanah.
- Tanda `+` menggabung teks. Angka diubah jadi teks dengan `teks(...)`.

Jalankan contoh lengkapnya: `examples/belajar-01.ones`.

## Pelajaran 2 — Memilih dan mengulang

```theones
hafalan = 7
jika hafalan >= 5 maka:
    ucap("MasyaAllah!")
selain:
    ucap("Terus semangat!")

ulangi 3 kali:
    ucap("Subhanallah")
```

- **`jika ... maka:`** memilih jalan berdasarkan keadaan; **`selain:`**
  adalah jalan lainnya.
- **`ulangi 3 kali:`** mengulang blok di bawahnya — seperti dzikir
  dengan hitungan yang jelas.
- **`ulangi nama dalam daftar:`** mengunjungi setiap isi daftar
  `["Al-Fatihah", "Al-Ikhlas", ...]` satu per satu.

Jalankan: `examples/belajar-02.ones`.

## Pelajaran 3 — Tabayyun: periksa sebelum percaya

Allah berfirman dalam Al-Hujurat ayat 6: bila datang orang fasik
membawa berita, maka periksalah dengan teliti. Di THE ONES ini bukan
sekadar nasihat — ini aturan bahasa:

```theones
kabar = haram("Katanya besok libur")
jika tabayyun(kabar) maka:
    ucap(kabar)
selain:
    ucap("Kabar belum terverifikasi, jangan disebar dulu.")
ayat pemeriksa(x):
    kembali panjang(teks(x)) > 0
tabayyun(kabar, pemeriksa)
bersih = taubat(kabar, "html")
ucap(bersih)
```

- Data dari luar (kiriman orang, isi berkas, ketikan pengguna) berstatus
  **`haram`** = belum terverifikasi.
- Data haram **tidak boleh** di-`ucap`, masuk `amanah: halal`, atau
  dicatat di `hisab`. Program akan menolak.
- **`tabayyun(x)`** memeriksa label: `benar` bila data bersih,
  `salah` bila masih haram. Ini saja tidak cukup untuk membersihkan.
- **`tabayyun(x, pemeriksa)`** memeriksa sungguhan: ayat pemeriksa
  menyatakan data boleh dipercaya.
- **`taubat(x, konteks)`** membersihkan data yang sudah terverifikasi
  menjadi halal, sesuai konteksnya (`"html"`, `"sql"`, `"shell"`,
  `"teks"`). Tidak ada jalan pintas relabel.

Jalankan: `examples/belajar-03.ones`. Di sana juga ada `tambah()`
(menambah isi daftar) dan `gabung()` (menyambung daftar jadi teks).

## Pelajaran 4 — Kamus, untuk setiap, dan pecahan persis

**Kamus** menyimpan pasangan kunci dan nilai, seperti catatan rapi:

```theones
profil = {"nama": "Fatimah", "cita": "hafizah dan programmer"}
ucap(profil["nama"])
profil["hafalan"] = 7
```

**`untuk setiap`** mengunjungi isi daftar, kamus, atau teks satu per
satu:

```theones
untuk setiap kunci_profil dalam profil:
    ucap(kunci_profil + ": " + profil[kunci_profil])
```

**Pecahan** di THE ONES persis, tidak kira-kira. Di banyak bahasa
`1/3 + 1/6` hasilnya 0,499999... yang hampir setengah. Di THE ONES:

```theones
ucap(1/3 + 1/6)          # 1/2, tepat
ucap(120000000 * 1/8)    # contoh: bagian istri bila ada anak (An-Nisa: 12)
```

Itulah kenapa hitungan waris dan zakat di pustaka THE ONES
(`pustaka/waris.ones`, `pustaka/zakat.ones`) tidak kehilangan nilai
karena pembulatan di dalam hitungannya. Pustaka itu alat belajar
dengan cakupan sederhana, bukan fatwa — perkara waris/zakat sungguhan
tanyakan kepada ahli ilmu. Kalau memang ingin bentuk desimal,
minta secara sadar dengan `desimal(1/8)` → 0.125.

Jalankan: `examples/belajar-04.ones`. Contoh lain: `examples/kamus.ones`,
`examples/untuk-setiap.ones`, `examples/zakat.ones`.

## Latihan

Kerjakan dulu, baru lihat jawabannya.

**Latihan 1.** Buat program yang mengucapkan namamu dan surah favoritmu.

**Latihan 2.** Buat program yang mengucapkan "Alhamdulillah" sebanyak
5 kali memakai `ulangi`.

**Latihan 3.** Simpan daftar 3 nama teman, lalu ucapkan jumlahnya
memakai `panjang()`.

**Latihan 4 (tantangan).** Terima kabar dengan `haram(...)`, periksa
dengan `tabayyun`, dan hanya ucapkan setelah `taubat`.

### Jawaban

```theones
# Latihan 1
bismillah
niat: "latihan 1"
surah Latihan:
    ayat utama:
        nama = "Fatimah"
        surah_favorit = "Ar-Rahman"
        ucap(nama + " suka surah " + surah_favorit)
```

```theones
# Latihan 2
bismillah
niat: "latihan 2"
surah Latihan:
    ayat utama:
        ulangi 5 kali:
            ucap("Alhamdulillah")
```

```theones
# Latihan 3
bismillah
niat: "latihan 3"
surah Latihan:
    ayat utama:
        teman = ["Aisyah", "Maryam", "Khadijah"]
        ucap("Temanku ada " + teks(panjang(teman)))
```

```theones
# Latihan 4
bismillah
niat: "latihan 4"
surah Latihan:
    ayat utama:
        kabar = haram("Besok ada kajian <katanya>")
        jika tabayyun(kabar) maka:
            ucap(kabar)
        selain:
            ayat pemeriksa(x):
                kembali panjang(teks(x)) > 0
            tabayyun(kabar, pemeriksa)
            ucap(taubat(kabar, "html"))
```

## Selanjutnya

- Baca contoh lain di `examples/`: `sapa`, `waris` (pembagian waris
  An-Nisa), `refrain` (Ar-Rahman), `amanah`.
- Spesifikasi lengkap bahasa: [../SPEC.md](../SPEC.md).
- Ingat selalu: niat yang baik, periksa sebelum percaya, jaga amanah,
  dan catat hisabmu. Selamat belajar!
- Untuk orang tua/guru: batas antara prinsip Al-Qur'an/hadits dan
  rancangan bahasa dijelaskan di `docs/hadits.md` dan
  `docs/sari-alquran.md` (bukan tafsir, bukan fatwa).
