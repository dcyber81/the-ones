# Keamanan Kontrak dengan Tipe Halal/Haram

Dokumen desain: bagaimana sistem tipe `halal`/`haram` THE ONES — yang
sudah berjalan di interpreter — diperluas menjadi bahasa keamanan untuk
smart contract. Ini desain, bukan kode produksi; pseudocode di bawah
menunjukkan bentuknya. Istilah halal/haram di sini status verifikasi
data dalam rancangan bahasa (tabayyun Al-Hujurat: 6, amanah
An-Nisa: 58), bukan fatwa bahwa suatu kontrak tertentu halal.

## Masalahnya

Di Solidity dan bahasa kontrak lain, semua nilai setara: alamat dari
`msg.sender`, jumlah dari calldata penyerang, dan saldo vault yang
terpercaya adalah tipe yang sama (`address`, `uint256`). Bug-bug mahal
lahir dari pencampuran itu:

- jumlah dari calldata langsung dipakai sebagai jumlah transfer,
- alamat penerima dari input pengguna tidak diverifikasi,
- data oracle/relayer dipercaya tanpa pemeriksaan,
- dana titipan (vault) bisa disentuh fungsi yang tidak berhak.

Audit manual menangkap sebagian; bahasa yang netral tidak membantu
sama sekali. THE ONES mengambil posisi sebaliknya: **aliran dana dan
data punya status, dan bahasa menegakkannya.**

## Pemetaan konsep

| Konsep THE ONES | Di kontrak | Aturan bahasa |
|---|---|---|
| `haram` | calldata, msg.value dari pihak tak dikenal, data oracle/relayer, hasil panggilan eksternal | belum terverifikasi; menular lewat operasi |
| `tabayyun(x)` | verifikasi tanda tangan, cek allowlist, validasi rentang, bukti Merkle | satu-satunya pintu pemeriksaan |
| `taubat(x)` | sanitasi terverifikasi: clamp, normalisasi, konversi satuan yang terbukti | mengubah haram → halal hanya lewat jalur yang dinyatakan |
| `halal` | saldo vault, konfigurasi admin, nilai hasil verifikasi | boleh mengalir ke transfer/catatan |
| `amanah` | vault titipan, alamat payout, parameter immutable | tidak bisa diubah setelah ditetapkan |
| `amanah: halal` | vault yang menolak dana/data belum terverifikasi | penolakan mekanis, bukan konvensi |
| `hisab.catat()` | event log audit wajib | setiap perpindahan dana tercatat |
| `niat` | deklarasi tujuan kontrak | kontrak tanpa niat tidak bisa di-deploy |
| `tawakkal` | pola pull-payment / graceful failure | kegagalan eksternal tidak membekukan dana |

## Contoh pseudocode

```theones
bismillah
niat: "vault titipan: dana pengguna dijaga, hanya keluar ke pemilik terverifikasi"

surah VaultTitipan:
    amanah pemilik: halal = tabayyun_alamat(msg_pengirim_deploy)
    saldo = 0

    ayat setor(jumlah):
        # jumlah dari calldata: haram secara bawaan
        jika tidak tabayyun(jumlah > 0 dan jumlah <= batas_setor) maka:
            kembali salah
        bersih = taubat(jumlah)          # satuan dinormalisasi, terbukti
        saldo = saldo + bersih
        hisab.catat("setor terverifikasi")
        kembali benar

    ayat tarik(jumlah, penerima):
        # penerima dari luar: haram. Transfer ke alamat haram DITOLAK bahasa.
        jika tidak tabayyun(penerima == pemilik) maka:
            kembali salah
        amanah tujuan: halal = taubat(penerima)
        tawakkal:
            kirim(tujuan, taubat(jumlah))
        jika_gagal galat:
            hisab.catat("tarik gagal, dana tetap di vault: " + galat)
            kembali salah
        hisab.catat("tarik selesai ke pemilik terverifikasi")
        kembali benar
```

Perhatikan apa yang **tidak bisa ditulis** di bahasa ini:

- `kirim(penerima, jumlah)` langsung dari calldata — penerima dan jumlah
  berstatus haram; `kirim` adalah konteks halal, kompiler menolak.
- Mengubah `pemilik` setelah deploy — `amanah` menolak penugasan ulang.
- Transfer tanpa catatan — `kirim` mewajibkan `hisab.catat` di jalur
  yang sama (aturan desain: efek dana tanpa hisab adalah galat kompilasi).
- Deploy tanpa `niat` — ditolak sebelum bytecode ada.

## Kenapa ini baru

Taint tracking ada di riset keamanan (mis. tipe keamanan informasi),
dan `immutable` ada di Solidity. Usulan THE ONES adalah gabungannya
sebagai **sistem tipe aliran dana yang wajib** (klaim kebaruan atas
gabungan ini belum kami buktikan lewat survei literatur): status halal/haram
menempel pada setiap nilai, menular lewat operasi, dan hanya bisa
dibersihkan lewat verifikasi yang dinyatakan eksplisit — dibingkai oleh
konsep yang sudah dipahami ratusan juta orang: halal, haram, amanah,
tabayyun, hisab. Bahasa lain bertanya "bisa jalan nggak?"; THE ONES
bertanya "pantas jalan nggak?"

## Jalan menuju implementasi

1. **Sekarang (v0.2):** taint halal/haram berjalan di interpreter untuk
   data; `amanah`, `tabayyun`, `taubat`, `hisab` ditegakkan mekanis.
2. **Berikutnya:** pemeriksa statis (analisis aliran sebelum program
   jalan) + anotasi konteks halal yang bisa dideklarasikan pengguna.
3. **Kontrak:** jalur utama `.ones` → bytecode EVM langsung (sudah
   ada subsetnya, lihat `docs/kripto-evm.md`); transpiler subset
   THE ONES → Solidity/Yul hanya sebagai jembatan/referensi
   pembanding (`kripto/AmanahVault.sol` pun demikian: belum diaudit,
   tidak di-deploy, bukan untuk dana nyata), dengan pemeriksaan
   taint saat kompilasi; `amanah` → `immutable`, `hisab.catat` →
   event, `tawakkal` → pola pull-payment.
4. **Verifikasi:** uji properti — tidak ada jalur dari sumber haram ke
   `kirim` tanpa melewati `tabayyun`/`taubat`.

Sumber prinsipnya tetap sama: Al-Qur'an petunjuk sampai akhir zaman —
termasuk untuk kode yang memegang titipan orang.
