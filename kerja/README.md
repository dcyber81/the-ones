# THE ONES di kerja kami

Folder ini berisi program THE ONES yang benar-benar kami pakai dalam
pekerjaan bug bounty — bukan contoh mainan. Prinsipnya dieksekusi mesin,
bukan cuma slogan: program menolak jalan kalau niat tidak dinyatakan,
data luar tidak bisa masuk catatan sebelum diverifikasi, dan alamat
payout terkunci sebagai `amanah` yang tidak bisa diubah di tengah jalan.

## audit-minerva.ones

Alur audit Minerva (direct bug bounty) sebagai program:

```bash
python3 theones.py kerja/audit-minerva.ones
```

Isinya:

1. **Niat + amanah** — target dan dompet payout
   (`0xf92992f97aA4D2c59a9BA456d2ffa5ba7f72c98D`, Binance Agentic Wallet)
   dideklarasikan sebagai `amanah`; payout `: halal` menolak data haram.
2. **Checklist tabayyun** — daftar periksa sebelum laporan dikirim:
   baca scope, riset referensi, PoC dieksekusi lokal, tidak menyerang
   mainnet, severity jujur, lapor privat, cek duplikat. Item yang belum
   lolos ditandai `[ ]` dan program mengingatkan jangan submit dulu.
3. **Antrean temuan** — urutan filing dari nilai tertinggi (P1 → A1 → P2
   → D1 → C1 → L4-1).
4. **Data luar = haram** — klaim hunter lain tidak dipercaya dan tidak
   disebar sampai `tabayyun()` + `taubat()` membersihkannya; baru boleh
   masuk `amanah: halal` dan catatan.
5. **Hisab** — setiap langkah tercatat dan dicetak sebagai jejak audit
   di akhir program.

## Cara pakai per audit

1. Salin `audit-minerva.ones` jadi `audit-<target>.ones`.
2. Ganti `target`, isi `checklist` sesuai keadaan sebenarnya
   (`benar`/`salah` — jujur, timbangan lurus), dan isi `antrean`
   dengan temuan target itu.
3. Jalankan sebelum submit laporan apa pun. Kalau ada `[ ]`, selesaikan
   dulu — program ini gerbang terakhir sebelum laporan keluar.
4. Simpan keluaran `=== HISAB ===` bersama paket bukti laporan.

## Kenapa ditulis sebagai program, bukan dokumen

Dokumen bisa diabaikan; program yang menolak jalan tidak bisa.
`amanah` tidak bisa diubah diam-diam, data `haram` tidak bisa bocor ke
catatan, dan `hisab` selalu tercetak. Itu bedanya prinsip yang
dinyatakan dan prinsip yang ditegakkan.
