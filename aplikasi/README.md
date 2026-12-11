# Aplikasi THE ONES — bahasa yang dipakai hidup

Empat program `.ones` untuk kerja dan hidup sehari-hari. Semuanya
disiplin yang sama: **niat** dinyatakan, data dari luar berstatus
haram sampai **tabayyun** + **taubat**, titipan dikunci **amanah**,
dan semua tercatat di **hisab**.

Jalankan dari root repo:

```bash
python3 theones.py aplikasi/laporan-harian.ones
python3 theones.py aplikasi/keuangan.ones
python3 theones.py aplikasi/jadwal-ibadah.ones
python3 theones.py aplikasi/audit.ones
```

## 1. laporan-harian.ones — hisab kerja harian

Membaca `kerja/hari-ini.txt`, mencetak laporan terstruktur
(selesai / berjalan / besok / kendala) + hisab.

**Cara Miftah menyunting:** buka `kerja/hari-ini.txt`, ganti isinya
tiap hari. Format tiap baris `jenis | isi`, jenisnya: `tanggal`,
`selesai`, `berjalan`, `besok`, `kendala`. Baris `#` adalah komentar.

## 2. keuangan.ones — rezeki, zakat, tabungan anak

Membaca `aplikasi/data-keuangan.txt`: arus kas masuk/keluar, saldo,
kemajuan target tabungan anak (amanah, pecahan eksak), dan cek
zakat mal 1/40 terhadap nisab 85 gram emas dari `pustaka/zakat.ones`.

**Cara Miftah menyunting:** buka `aplikasi/data-keuangan.txt`.
Baris `masuk | keterangan | jumlah` dan `keluar | keterangan | jumlah`
untuk arus kas; `harga_emas`, `tabungan_anak`, `target_anak` untuk
pengaturan. Angka contoh di berkas itu contoh — ganti dengan angka
sungguhan. Untuk kewajiban zakat sungguhan, tanyakan amil setempat.

## 3. jadwal-ibadah.ones — waktu adalah amanah

Menampilkan jadwal shalat harian + penghitung dzikir 33×3
(Subhanallah, Alhamdulillah, Allahu Akbar).

**Jujur:** ini *template*. Jamnya contoh dan tidak diambil dari
sumber mana pun — **sunting sendiri** daftar `jadwal` di dalam
`aplikasi/jadwal-ibadah.ones` sesuai jadwal shalat kotamu dari
masjid/aplikasi resmi setempat. Jam disimpan sebagai `amanah`:
sekali ditetapkan, program tidak mengubahnya di tengah jalan.

## 4. audit.ones — templat audit bug bounty umum

Generalisasi `kerja/audit-minerva.ones` untuk target apa pun.
Membaca `aplikasi/data-audit.txt` (atau berkas lain lewat argumen,
jalur relatif terhadap folder `aplikasi/`):

```bash
python3 theones.py aplikasi/audit.ones
python3 theones.py aplikasi/audit.ones data-target-lain.txt
```

**Cara Miftah menyunting:** buka `aplikasi/data-audit.txt` —
`target`, `payout` (dikunci amanah halal), `cek | item | ya/tidak`
untuk checklist tabayyun, `temuan` untuk antrean filing, `klaim`
untuk klaim dari luar yang haram sampai diverifikasi. Checklist
belum semua `ya` = program bilang jangan submit dulu.

## Tes

```bash
python3 tests/test_aplikasi.py
```

Memastikan keempat aplikasi berjalan (exit 0) dan memuat keluaran
kuncinya, termasuk hisab.
