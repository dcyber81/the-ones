# Bukti THE ONES — yang terbukti, dan cara membuktikannya

Miftah (2026-12-11): *"Ok dan itu harus bisa terbukti."*

Dokumen ini bukan klaim. Setiap butir di bawah bisa dijalankan ulang oleh
siapa pun dari repo ini:

```bash
bash bukti.sh                  # tes properti + self-hosting berlapis dua
python3 tests/test_properti.py # invarian saja (cepat, ~1 detik)
python3 tests/run_tests.py     # suite penuh (contoh, galat, self-host)
```

Angka-angka di bawah adalah hasil jalan sungguhan pada 2026-12-11,
seed acak tetap `20261211` — jalankan lagi, hasilnya sama persis.

## a. Bahasa ini berdiri sendiri

Interpreter THE ONES ditulis dalam THE ONES sendiri
(`selfhost/theones.ones`, 2.005 baris murni `.ones`). Buktinya berlapis dua —
THE ONES menjalankan THE ONES yang menjalankan program:

```
$ python3 theones.py selfhost/theones.ones selfhost/theones.ones examples/sapa.ones
Assalamualaikum, Miftah
=== HISAB ===
1. sapa selesai
```

Outputnya **sama persis** dengan jalan langsung (`bukti.sh` membandingkan
keduanya dan gagal bila berbeda). Contoh lain — waris, refrain, zakat, kamus,
amanah, impor, belajar-01..04, audit-minerva — juga cocok persis lewat
self-host, ditegaskan di `tests/run_tests.py`.

`theones.py` adalah runtime bootstrap (tangga pertama, seperti Python lahir
di C dan Rust di OCaml), bukan bahasanya. Bahasanya didefinisikan oleh
`SPEC.md` + implementasi self-host.

## b. Prinsip ditegakkan mesin, bukan slogan

Tes properti (`tests/test_properti.py`) membangkitkan program dan masukan
acak lalu menegakkan invariannya. Hasil: **1.740 kasus, 1.740 invarian
bertahan, 0 gagal.**

| Prinsip | Invarian yang ditegaskan | Kasus |
|---|---|---|
| **Bismillah + niat** | Program tanpa bismillah, tanpa niat, niat kosong, atau bismillah sesudah surah **selalu ditolak** sebelum satu baris pun jalan; program yang sah selalu diterima | 320 |
| **Amanah** | Nilai amanah **tidak pernah berubah** — dicoba diubah langsung, dideklarasikan ulang, ditambah di loop, diubah di dalam `jika`; dibaca berkali-kali selalu sama | 300 |
| **Haram / taubat** | Data haram **tidak pernah sampai** ke `ucap()`, `hisab.catat()`, atau `amanah: halal` tanpa `taubat()` — termasuk disamarkan lewat gabung teks, huruf besar, potong, ganti, daftar, kamus, `tambah`, `gabung`, `teks()`. Jalan sah lewat `taubat()` selalu terbuka | 400 |
| **Hisab** | Catatan hisab **selalu tercetak**, lengkap, dan berurutan — termasuk saat program gagal di tengah jalan (pembagian nol sesudah mencatat) | 120 |
| **Adil (pecahan)** | Aritmetika pecahan eksak: `a/b + c/d` dan `a/b × c/d` selalu tepat, membagi harta ke pecahan berjumlah 1 selalu kembali utuh, tidak ada desimal diam-diam | 200 |

Catatan jujur dari proses pembuktian ini: invarian hisab **semula gagal**
pada program yang galat di tengah jalan — catatan hilang bersama
kegagalannya. Itu celah prinsip, dan diperbaiki di runtime bootstrap
(hisab dicetak di `finally`). Bukti yang baik memang harus bisa menemukan
celah di rumah sendiri.

## c. Matematika eksak: waris dan zakat tanpa pembulatan

- **Waris** (200 keluarga acak: istri/suami, ibu, ayah, 0–5 anak laki-laki,
  0–5 anak perempuan; harta dari Rp1 sampai Rp10¹², termasuk bilangan prima
  999.999.937): total semua bagian **selalu tepat sama dengan harta**,
  dihitung sebagai pecahan eksak — tidak ada satu pun desimal. Timbangan
  lurus secara matematis, bukan kira-kira.
- **Zakat** (200 kasus acak): zakat mal tepat 1/40 di atas nisab 85 gram
  emas dan tepat 0 di bawahnya; pertanian tepat 1/10 (tadah hujan) atau
  1/20 (diairi sendiri) di atas nisab 653 kg; fitrah tepat 5/2 kg per jiwa.
  Semua dibandingkan terhadap pecahan eksak, bukan toleransi float.

Cakupan waris sederhana ini belum menangani 'aul (total bagian tetap
melebihi harta), radd, kakek/nenek, dan saudara — kasus 'aul disaring dari
tes dan dinyatakan terbuka di `pustaka/waris.ones`, bukan dibulatkan
diam-diam. Ini alat belajar/perkiraan, bukan fatwa.

## d. Metode compare menghasilkan temuan nyata

Standar pembandingnya Al-Qur'an itu sendiri — sempurna, tanpa celah di aspek
mana pun (lihat `docs/metode-compare.md`). Sistem target di-diff terhadap
standar itu prinsip demi prinsip; setiap gap adalah kandidat bug.

Penerapan pertama ke Minerva (2026-12-11, rincian di repo kerja bug bounty,
`theones-compare-2026-12-11.md`):

- **Retroaktif:** seluruh antrean temuan gelombang 2–8 — 15+ kelas
  Medium/Critical dan ~25 Minor — terpetakan ke prinsip **tanpa sisa**.
  Antrean terpadat: kejujuran (displayed ≠ signed), tabayyun, amanah.
  Prinsip niat bersih — metode ini juga memberi verdict negatif yang jujur.
- **Perburuan baru per prinsip:** 6 kandidat Minor baru ditemukan yang tidak
  ada di antrean sebelumnya (label "Backed up" tanpa backup nyata, tx
  pending dipalsukan jadi "Failed", tx revert tampil "+1.000 MRV
  Confirmed", dan lain-lain), masing-masing dengan harness PoC lokal yang
  lolos (lane A 10/10, B 8/8, C 5/5).

Metode yang lahir dari gagasan ini bukan teori — ia sudah menghasilkan
temuan yang bisa diajukan.

## e. Batas jujur: yang belum terbukti

Timbangan lurus juga soal diri sendiri. Yang **belum** terbukti:

- **Kecepatan.** Self-hosting berlapis dua butuh ~17 detik untuk program
  sekecil sapa. Interpreter ini membuktikan kemandirian, bukan performa.
- **Kode mesin native.** Belum ada compiler ke bytecode apalagi kode mesin;
  `theones.py` belum pensiun. Peta jalannya ada di `docs/self-hosting.md`.
- **Hisab saat galat di self-host.** Runtime bootstrap sudah mencetak hisab
  walau program gagal; interpreter self-host belum (catatan target hilang
  bila program target galat, dan kode keluarnya belum meneruskan kegagalan).
- **Pesan galat self-host** belum ada nomor baris/dwibahasa; nama non-ASCII
  belum didukung lexer self-host.
- **Waris lengkap.** 'Aul, radd, dan ahli waris lain di luar cakupan
  sederhana belum diimplementasikan (lihat butir c).
- **Skala.** Belum ada program besar, pustaka luas, atau pengguna di luar
  kami. Yang terbukti adalah fondasinya: bahasa berdiri sendiri, prinsipnya
  ditegakkan mesin di 1.740 kasus acak, matematikanya eksak, dan metodenya
  menghasilkan temuan nyata.

Yang sempurna adalah sumbernya. Implementasi manusia ini dibuktikan
selangkah demi selangkah — dan setiap celah yang ditemukan bukti, diperbaiki,
bukan disembunyikan.
