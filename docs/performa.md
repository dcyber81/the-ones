# Performa THE ONES — angka terukur, bukan klaim

Dokumen ini mencatat hasil `alat/benchmark.py`: program yang sama
dijalankan lewat empat jalur eksekusi dan diukur waktu dindingnya.
Tujuannya kejujuran, bukan pamer: THE ONES hari ini **lambat**
dibanding bahasa matang, dan angka di bawah menunjukkan seberapa
lambat, di mana, dan kenapa. Tidak ada angka di sini yang tidak
keluar dari menjalankan alatnya; jalankan ulang untuk memeriksa:

```sh
python3 alat/benchmark.py            # median 3x per sel
python3 alat/benchmark.py --ulang 5  # lebih stabil, lebih lama
```

## Program dan jalur

| Program | Beban |
|---|---|
| `examples/sapa.ones` | program terkecil — garis dasar biaya startup + satu hisab |
| `alat/bench/fib.ones` | fib(17) rekursif naif, 5,167 panggilan ayat |
| `alat/bench/jumlah-loop.ones` | `ulangi selama`: jumlah 1..5,000 |
| `alat/bench/waris-aritmetika.ones` | 2,000x pembagian waris pecahan eksak (istri 1/8, ibu 1/6, anak sisa dari Rp120,000,000) |

Jalur: **bootstrap** `python3 theones.py`, **selfhost**
`python3 theones.py selfhost/theones.ones`, **vm**
`sistem/vm-standalone/theones-vm` (kompilasi `.ones` → bytecode
termasuk di tiap jalan, karena itulah yang dialami pemakai jalur
ini), **ke-c** biner native dari `sistem/ke-c/kompilasi.py`
(kompilasi sekali, dilaporkan terpisah, tidak masuk median jalan).

Yang diukur: waktu dinding proses utuh — startup, baca/lex/parse
(atau kompilasi untuk VM), eksekusi, cetak, dan satu
`hisab.catat` di akhir. Bukan eksekusi murni; biaya startup sengaja
tidak disembunyikan, baris `sapa` menunjukkan besarnya.
`THEONES_HISAB_LOG` diarahkan ke berkas sementara yang dikosongkan
tiap jalan supaya rantai hisab yang memanjang tidak menggeser
angka; penulisan satu entri hisab tetap terukur. Keluaran baris
pertama tiap jalur wajib sama dengan hasil hitung tangan; beda
ditandai gagal, bukan dirata-rata.

## Hasil

Catatan mesin: Linux x86_64 di VM bersama, CPU AMD EPYC 9D25
(4 CPU terlihat, dipakai bergantian dengan beban lain — angka
waktu dinding bisa bergeser antar-jalan; rentang min–maks di tabel
menunjukkan sebarannya), Python 3.12.3, cc Ubuntu 13.3.0.
Diukur 2026-12-11 09:26 UTC, median 3x jalan per sel, rentang
min–maks dalam kurung:

| Program | bootstrap | selfhost | vm | ke-c |
|---|---|---|---|---|
| `examples/sapa.ones` | 161 ms (136 ms–165 ms) | 285 ms (276 ms–287 ms) | 262 ms (253 ms–291 ms) | 1,2 ms (1,1 ms–1,6 ms) |
| `alat/bench/fib.ones` | 210 ms (209 ms–213 ms) | 8,75 dtk (8,66 dtk–8,78 dtk) | 10,18 dtk (10,07 dtk–10,31 dtk) | 1,4 ms (1,2 ms–1,6 ms) |
| `alat/bench/jumlah-loop.ones` | 186 ms (180 ms–192 ms) | 9,45 dtk (9,44 dtk–9,56 dtk) | 11,25 dtk (11,16 dtk–11,48 dtk) | 1,7 ms (1,3 ms–2,2 ms) |
| `alat/bench/waris-aritmetika.ones` | 213 ms (211 ms–283 ms) | 9,85 dtk (9,69 dtk–9,88 dtk) | 12,77 dtk (12,42 dtk–12,79 dtk) | 1,5 ms (1,4 ms–1,9 ms) |

Rasio median terhadap bootstrap (program sama):

- sapa (startup): selfhost 1,77x, vm 1,62x, ke-c 0,01x
- fib: selfhost 41,68x, vm 48,45x, ke-c 0,01x
- jumlah-loop: selfhost 50,73x, vm 60,37x, ke-c 0,01x
- waris-aritmetika: selfhost 46,27x, vm 59,99x, ke-c 0,01x

Kompilasi ke-C sekali per program (tidak masuk median jalan):

- sapa (startup) lewat ke-c: kompilasi sekali 247 ms (tidak masuk median jalan)
- fib lewat ke-c: kompilasi sekali 251 ms (tidak masuk median jalan)
- jumlah-loop lewat ke-c: kompilasi sekali 270 ms (tidak masuk median jalan)
- waris-aritmetika lewat ke-c: kompilasi sekali 293 ms (tidak masuk median jalan)

Keempat program jalan di keempat jalur dan keluarannya sama
(baris pertama diperiksa alat terhadap hasil hitung tangan:
1597, 12502500, 240000000000).

## Cara membaca angka ini (dan batasnya)

- **Startup mendominasi jalur cepat pada ukuran ini.** `sapa`
  (hampir tanpa beban) sudah 161 ms di bootstrap, 285 ms di
  self-host, 262 ms di VM, 1,2 ms di biner native. Jadi dari
  210 ms bootstrap untuk fib, hanya ±50 ms yang eksekusi;
  sisanya startup CPython + parse. Rasio ke-C ±0,01x terhadap
  bootstrap pada tabel ini sebagian besar adalah selisih startup,
  bukan bukti eksekusi native tepat 100x lebih cepat — beban yang
  lebih besar akan mengubah rasio itu (ke arah mana, hanya
  pengukuran beban besar yang bisa menjawab; beban besar tidak
  dipakai di sini karena jalur terlambatnya jadi menit-menitan,
  lihat di bawah).
- **Self-host dan VM ±40–60x lebih lambat dari bootstrap** untuk
  beban hitung (fib 41,7x/48,5x; loop 50,7x/60,4x; waris
  46,3x/60,0x), tetapi hanya ±1,6–1,8x untuk `sapa`. Polanya
  jelas: startup mereka tidak jauh beda, eksekusi per
  pernyataannya yang mahal — dua lapis penafsiran (lihat bawah).
  VM sedikit lebih lambat dari self-host di sini, dan angka VM
  termasuk kompilasi `.ones` → bytecode di tiap jalan.
- **Ukuran beban dipilih untuk jalur terlambat.** Probe sekali
  jalan sebelum benchmark ini (mesin sedang lebih terbebani):
  fib(20) 59,8 dtk self-host / 67,1 dtk VM; loop 50,000
  169,9/145,4 dtk; waris 20,000x 139,0/130,0 dtk, sementara
  bootstrap-nya 0,5–2,5 dtk. Beban di tabel diperkecil ±10x
  supaya benchmark selesai dalam ±3 menit dan bisa diulang;
  konsekuensinya jalur cepat terlihat startup-dominated, seperti
  diakui di poin pertama.
- **Biner native memang menghilangkan Python**, dan pada beban
  ini selesai dalam 1,2–1,7 ms termasuk startup proses. Itu
  nyata, tetapi subsetnya terbatas (lihat "Yang tidak diklaim")
  dan kompilasinya sendiri ±250–300 ms sekali per program.

## Kenapa lambat: biaya aturan yang disengaja

Sebagian kelambatan adalah harga aturan bahasa yang memang dipilih,
bukan sekadar implementasi belum dioptimalkan. Rinciannya per aturan:

- **Niat** (`bismillah` + `niat: "..."` wajib): diperiksa sekali
  saat parse. Biayanya tetap dan kecil — tidak tumbuh bersama
  beban program. Ini aturan termurah di bahasa ini.
- **Amanah**: setiap penugasan memeriksa apakah nama tujuan adalah
  amanah beku (pencarian lingkungan + cek bendera), dan nilai
  daftar/kamus amanah disalin-beku mendalam saat dideklarasikan
  supaya alias pun tidak bisa mengubahnya. Di program benchmark
  hanya `harta` yang amanah, jadi yang terukur di sini terutama
  cek per penugasan, bukan salin-beku besar.
- **Taint halal/haram**: setiap nilai dibungkus objek `Nilai`
  (isi + status haram/terverifikasi/luar), dan setiap hasil operasi
  membuat bungkus baru yang mewarisi status sumbernya. Artinya
  aritmetika sederhana pun membayar alokasi objek + pemeriksaan
  status per operasi — inilah salah satu pajak per-operasi utama di jalur
  interpreter (porsi persisnya belum diukur terpisah), dibayar bahkan untuk data yang tidak pernah haram.
- **Hisab**: satu `hisab.catat` per program benchmark: hash SHA-256
  berantai + HMAC + tulis append ke log di bootstrap; dicetak tanpa
  rantai di self-host/ke-C; entri VM sendiri di jalur VM. Sekali
  per program di sini, jadi kecil — tetapi program yang mencatat
  hisab di dalam loop akan membayarnya per catatan, termasuk I/O.
- **Pecahan eksak**: angka adalah `Fraction` Python (bootstrap/
  self-host/VM) atau `struct Pecahan` ternormalisasi (ke-C), bukan
  float/int mesin. Setiap `+ - * /` menormalkan pecahan (FPB).
  Waris 1/8 + 1/6 memang tidak kehilangan sepeser pun karena
  pembulatan — dan memang membayar untuk itu per operasi.
- **Batas langkah/rekursi**: penghitung langkah ditambah dan
  dibandingkan per pernyataan supaya loop tak berujung berhenti
  dengan galat jelas. Kecil per pernyataan, tapi tidak nol, dan
  dibayar semua program.
- **Dua lapis penafsiran**: self-host adalah interpreter THE ONES
  yang dijalankan interpreter Python; VM adalah compiler+VM THE
  ONES di atas interpreter Python yang tertanam. Setiap pernyataan
  program membayar penafsiran di dua lapis. Ini, bukan aturan di
  atas, penyebab utama jurang self-host/VM terhadap bootstrap —
  dan alasan keduanya adalah bukti kemandirian, bukan jalur
  performa.
- **Startup Python**: tiga dari empat jalur membayar startup
  CPython + parse `theones.py` (dan untuk self-host, parse
  interpreter 2,303 baris `selfhost/theones.ones`; untuk VM, parse
  compiler+VM tertanam) sebelum program pemakai jalan. Baris
  `sapa` mengisolasi biaya ini. Hanya biner ke-C yang bebas
  darinya — dan subsetnya paling sempit.

## Yang tidak diklaim

- Tidak ada klaim "cepat", "sekelas bahasa X", atau perbandingan
  dengan bahasa lain: tidak ada benchmark bahasa lain yang
  dijalankan di sini, jadi tidak ada dasarnya.
- Angka mutlak hanya berlaku untuk mesin dan beban saat diukur
  (lihat catatan mesin); rasio antarjalur pada mesin yang sama
  lebih bermakna, itu pun hanya untuk tiga program kecil ini.
- Jalur ke-C cepat **untuk subsetnya** (ayat berparameter dan
  rekursi kini termasuk; kelas/jaringan/berkas dan sebagian fitur
  lain belum — batas persisnya di `sistem/ke-c/README.md`).
  Kecepatan subset bukan kecepatan bahasa penuh.
- Belum ada: kode mesin native untuk bahasa penuh, JIT, manajemen
  memori terukur. Daftar jujurnya di `docs/keterbatasan.md` dan
  `docs/checklist-stabilitas.md`.
