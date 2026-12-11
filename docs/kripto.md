# THE ONES di Kripto

Kalau Al-Qur'an petunjuk sampai akhir zaman, maka sistem yang memegang
titipan orang di chain pun bisa — dan harus — dipandu prinsip yang
sama. Dokumen ini memetakan prinsip THE ONES ke sistem kripto, dengan
model yang berjalan (`kripto/vault.ones`) dan implementasi referensi
(`kripto/AmanahVault.sol`).

**Ruang lingkup jujur:** ini model + kontrak referensi. Belum diaudit,
**tidak di-deploy ke mana pun**, dan tidak memegang dana sungguhan.
Nilainya ada pada aturan yang ditegakkan mesin dan bisa diperiksa
siapa pun — bukan pada klaim.

## Pemetaan prinsip → aturan kripto

| Prinsip | Aturan di sistem kripto | Ditegakkan oleh |
|---|---|---|
| **Amanah** | Titipan hanya keluar ke pemiliknya; tidak ada fungsi admin drain/sweep, tidak ada pause/upgrade sepihak | Desain kontrak: fungsi itu tidak ada |
| **Niat** | Setiap setor/tarik menyatakan niatnya, tercatat on-chain | Parameter `niat` + event |
| **Tabayyun** | Yang ditampilkan = yang ditandatangani; setoran asing tidak dipercaya sebelum diverifikasi | Ringkasan sebelum eksekusi; karantina + hash bukti |
| **Halal/haram** | Dana dari sumber tak dikenal berstatus haram: dikarantina terpisah, tidak bercampur saldo bersih, tidak bisa ditarik sebelum tabayyun + taubat | Tipe taint THE ONES; mapping karantina di Solidity |
| **Hisab** | Setiap perubahan keadaan = event; dana masuk tanpa catatan ditolak | Event di semua jalur; `receive()` revert |
| **Adil** | Harga/fee lurus, pecahan eksak, sisa pembagian tidak hilang | Pecahan eksak THE ONES; integer math + sisa ke penerima sisa |
| **Laa tufsidu** | Tanpa rug, tanpa drain, tanpa judi/gharar dalam desain: tidak ada yield janji, tidak ada undian, tidak ada leverage | Ketiadaan fitur itu sendiri |
| **Zakat** | 1/40 eksak bila nisab (85 gram emas) + haul, ke amil | `tunaikanZakat`, pustaka zakat |
| **Waris** | Pecahan tetap An-Nisa terbagi otomatis, total = harta persis | `bagiWaris`, pustaka waris |

Perhatikan polanya: sebagian besar aturan ditegakkan oleh **ketiadaan**
— fungsi drain yang tidak pernah ditulis tidak bisa disalahgunakan,
admin yang tidak ada tidak bisa rug. Bahasa lain bertanya "bisa jalan
nggak?"; THE ONES bertanya "pantas jalan nggak?" — dan di kripto,
pertanyaan kedua itu yang menyelamatkan titipan orang.

## Model yang berjalan: `kripto/vault.ones`

Vault amanah multi-pengguna dalam THE ONES murni. Skenarionya:

1. Miftah dan Fatimah membuka akun amanah, menyetor dengan niat
   dinyatakan dan ringkasan ditampilkan sebelum eksekusi.
2. Setoran asing Rp30.000.000 untuk Miftah masuk **karantina**
   berstatus haram — mesin menolak mengucapkannya, apalagi menariknya.
3. "Penyerang" mencoba menarik akun Miftah — **ditolak amanah**.
4. Tabayyun + taubat melepas karantina ke saldo bersih.
5. Pemilik menarik untuk kebutuhan nyata; haul tercapai, zakat
   1/40 eksak (Rp3.000.000) ke dana amil; Fatimah belum nisab dan
   program mengatakannya jujur.
6. Miftah wafat: harta Rp117.000.000 terbagi waris eksak — istri
   1/8 = Rp14.625.000, ibu 1/6 = Rp19.500.000, anak laki-laki sisa
   Rp82.875.000. Total = harta persis.
7. Buku besar hisab tercetak lengkap, 13 catatan.

Jalankan: `python3 theones.py kripto/vault.ones`

## Jalur utama sekarang: langsung ke bytecode

Solidity hanya jembatan; rantai EVM berbicara bytecode.
`kripto/evm/compiler-evm.ones` mengompilasi `kripto/vault-mini.ones`
langsung menjadi bytecode EVM tanpa Solidity — lihat
[docs/kripto-evm.md](kripto-evm.md). Kontrak Solidity di bawah tetap
disimpan sebagai referensi pembanding.

## Implementasi referensi: `kripto/AmanahVault.sol`

Aturan yang sama dalam Solidity (ter-compile dengan Foundry/solc
0.8.x; peringatan linter saja). Keputusan desainnya:

- **Amil immutable**, ditetapkan saat deploy. Amil hanya bisa melepas
  karantina ke saldo bersih pemiliknya setelah tabayyun (hash bukti
  tercatat) dan menyatakan wafat (hash bukti tercatat). Amil tidak
  pernah menerima titipan selain zakat.
- **Setoran pihak lain selalu karantina** (`setorAsing`), tidak
  pernah langsung masuk saldo bersih penerima.
- **Penarikan hanya saldo bersih sendiri** (`tarik`), dengan niat
  tercatat. Tidak ada jalan menarik titipan orang lain.
- **Zakat** `tunaikanZakat(hargaEmasPerGram)`: nisab 85 gram + haul
  365 hari, 1/40 integer eksak, sisa pembagian tetap milik pemilik.
  Harga emas dinyatakan pemanggil — oracle adalah urusan tabayyun di
  luar model ini, dinyatakan terbuka.
- **Waris** `bagiWaris`: dapat dieksekusi siapa pun karena tidak ada
  diskresi — pecahan tetap An-Nisa (cakupan sederhana istri/ibu/satu
  anak laki-laki, mengikuti pustaka waris), sisa integer ke penerima
  sisa agar tidak ada dana nyangkut.
- **Hisab**: event di setiap perubahan keadaan; transfer ETH langsung
  tanpa catatan ditolak `receive()`/`fallback()`.

## Batas jujur

- Belum diaudit, belum di-deploy, bukan untuk dana sungguhan.
- Cakupan waris sederhana: belum 'aul/radd, kakek/nenek, saudara,
  wasiat/utang. Perkara sungguhan: konsultasikan ahli faraidh.
- Tabayyun karantina dan pernyataan wafat bertumpu pada amil +
  hash bukti; mekanisme bukti (dokumen, multisig amil, oracle harga
  emas) di luar model referensi ini.
- Token ERC-20 belum ditangani; model ini native coin saja.
- Zakat ditunaikan pemilik sendiri; tidak ada pemaksaan on-chain,
  karena amanah tidak digerakkan sepihak.

Sumber prinsipnya tidak berubah: Al-Qur'an yang sempurna, tanpa celah
dalam segala aspek — termasuk aspek memegang titipan orang di chain.
