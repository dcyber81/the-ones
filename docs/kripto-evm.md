# THE ONES berbicara langsung ke EVM

Pertanyaan Miftah: *"Ko diterjemahkan?"* — kenapa aturan vault amanah
kemarin diterjemahkan ke Solidity (`kripto/AmanahVault.sol`, yang
sejak awal hanya jembatan/referensi pembanding, bukan jalur utama)?

Jawaban jujurnya: rantai EVM tidak berbicara Solidity. Ia berbicara
**bytecode** — instruksi mesin seperti `CALLER`, `SSTORE`, `LOG2`,
`REVERT`. Solidity selama ini hanya jembatan: bahasa perantara yang
compiler-nya (solc) mengubah tulisan manusia menjadi bytecode itu.

Sekarang jembatannya tidak perlu. `kripto/evm/compiler-evm.ones`
adalah compiler yang **ditulis murni dalam THE ONES** dan mengubah
program kontrak `.ones` langsung menjadi bytecode EVM:

```
python3 theones.py kripto/evm/compiler-evm.ones kripto/vault-mini.ones
# -> 0x3360025561040a6012... (1052 byte: 18 byte init + 1034 byte runtime)
```

Tidak ada Solidity di jalur ini. Selector fungsi dan topic event
dihitung dengan **Keccak-256 yang diimplementasikan di dalam compiler
itu sendiri** (bahasa tidak punya operator bit, jadi XOR/AND 64-bit
dibangun dari tabel nibble dan aritmetika eksak).

## Program sumber: `kripto/vault-mini.ones`

Subset kontrak EVM dalam sintaks THE ONES:

| Tulisan THE ONES | Arti di mesin |
|---|---|
| `bismillah` + `niat: "..."` | wajib; tanpa itu compiler menolak |
| `amanah saldo_bersih: peta` | penyimpanan mapping alamat → angka (slot storage) |
| `amanah amil: alamat` | skalar alamat di slot storage: init code menyimpan `CALLER` pen-deploy ke slotnya (`CALLER PUSH1 slot SSTORE`), jadi **pen-deploy adalah amil awal** |
| `jika pengirim != amil maka: gagal` | penjaga hanya-amil: `SLOAD` amil, `CALLER`, `EQ`/`ISZERO` → `REVERT` |
| `jika hash_bukti == 0 maka: gagal` | pelepasan tanpa hash bukti ditolak |
| `hisab KarantinaDilepas(pengirim, pemilik, saldo_karantina[pemilik], hash_bukti)` | event 3 topic (amil + pemilik terindeks); data dua kata: jumlah, lalu hash bukti (`uint256`, bytes32-ish) |
| `amil = amil_baru` | penugasan skalar: muat nilai alamat, `PUSH` slot, `SSTORE` — mekanismenya dari compiler, izinnya dari penjaga program |
| `hisab AmilDiganti(amil, amil_baru)` | event rotasi: amil lama + amil baru terindeks, tanpa data; dipancarkan sebelum penugasan |
| `saldo_bersih[pemilik] = saldo_bersih[pemilik] + saldo_karantina[pemilik]` | ekspresi peta sebagai nilai: pindah catatan antar-peta (tanpa ETH bergerak) |
| `ayat setor_bersih():` | fungsi publik; selector dari nama + tipe parameter |
| `pengirim` / `nilai` | `CALLER` / `CALLVALUE` |
| `saldo_bersih[pengirim] = saldo_bersih[pengirim] + nilai` | `SLOAD`/`ADD`/`SSTORE` di kunci `keccak256(pengirim ++ slot)` |
| `jika jumlah > saldo_bersih[pengirim] maka: gagal` | penjaga → `REVERT` |
| `kirim(pengirim, jumlah)` | `CALL` transfer ETH ke pemilik amanah |
| `hisab Tarik(pengirim, jumlah)` | event log (`LOG2`), hisab on-chain |
| `kembali saldo_bersih[pengirim]` | `RETURN` 32 byte |

Aturan amanah yang ditegakkan bytecode hasil kompilasi:

- Titipan hanya keluar ke pemiliknya: `tarik` membaca saldo
  `pengirim` sendiri dan mengirim ke `pengirim` sendiri. Tidak ada
  jalan menarik saldo atau karantina orang lain — secara desain,
  bukan janji.
- Dana asing masuk karantina terpisah (`saldo_karantina`), tidak
  bercampur saldo bersih.
- Karantina tidak terkunci selamanya: sesudah tabayyun di luar
  rantai, **hanya amil** yang bisa
  `lepas_karantina(pemilik, hash_bukti)` — melepas **seluruh**
  karantina pemilik itu ke saldo bersih **pemiliknya**, bukan ke
  amil, dengan event
  `KarantinaDilepas(amil, pemilik, jumlah, hash_bukti)`.
  `hash_bukti` adalah angka 256-bit (mis. keccak256 dokumen
  tabayyun di luar rantai) yang tercatat sebagai kata data kedua
  event; **hash nol ditolak**, karantina kosong ditolak; pemilik
  lalu menarik sendiri lewat `tarik`. Amil tidak punya jalan
  mengambil dana siapa pun.
- **Tata kelola amil (syura/amanah):** amil awal adalah pen-deploy
  (disimpan init code ke slot storage). Hanya amil yang sedang
  menjabat yang bisa `ganti_amil(amil_baru)`; alamat nol ditolak;
  rotasi tercatat event `AmilDiganti(amil_lama, amil_baru)` (keduanya
  terindeks). Sesudah rotasi amil lama kehilangan kuasa lepas dan
  kuasa rotasi, amil baru yang memegangnya. Tidak ada multisig,
  timelock, atau pemulihan: satu amil tunggal tetap titik
  kepercayaan (lihat batas jujur).
- ETH yang masuk tanpa catatan (tanpa selector, termasuk transfer
  polos) ditolak `REVERT`: hisab tidak boleh ada yang lolos.
- Fungsi tidak terbayar menolak ETH terlampir; fungsi terbayar
  menolak nilai nol; selector asing ditolak.
- Setiap perubahan keadaan memancarkan event hisab.

## Bukti: deploy + skenario di anvil lokal

`python3 tests/test_evm.py` — **62 pemeriksaan lolos** (semua lokal,
rantai publik tidak disentuh):

- Kompilasi menghasilkan 1052 byte (init 18 byte + runtime 1034 byte);
  kedelapan selector dan kelima topic hisab cocok dengan perhitungan
  Keccak independen.
- Deploy dari akun ketiga (amil awal, terpisah dari pemilik dan
  penyetor asing) ke anvil lokal berhasil; `amil_saya()`
  mengembalikan alamat pen-deploy itu.
- `setor_bersih` 1 ETH → saldo 1 ETH, event `SetorBersih` tercatat.
- `setor_asing` 0,5 ETH dari akun lain → karantina 0,5 ETH, saldo
  bersih tidak berubah, event 3 topic.
- `tarik` 0,4 ETH oleh pemilik → saldo 0,6 ETH.
- Ditolak (revert): tarik oleh bukan pemilik/saldo nol, tarik
  melebihi saldo, tarik nol, setor tanpa nilai, ETH polos tanpa
  catatan, selector asing, tarik sambil melampirkan ETH.
- Pelepasan karantina: amil melepas dengan hash bukti nol ditolak;
  penyetor asing dan pemilik sendiri (bukan amil) ditolak melepas;
  amil melepas karantina kosong ditolak; lepas sambil melampirkan
  ETH ditolak; karantina utuh sesudah semua penolakan.
- Rotasi amil: bukan-amil (pemilik maupun penyetor asing) ditolak
  merotasi; rotasi ke alamat nol dan rotasi sambil melampirkan ETH
  ditolak; amil tidak berubah. Amil merotasi ke akun keempat →
  event `AmilDiganti` (terindeks amil lama + amil baru, tanpa data),
  `amil_saya()` = amil baru. Amil lama ditolak melepas karantina
  dan ditolak merotasi balik.
- Amil baru melepas 0,5 ETH karantina pemilik dengan hash bukti →
  event `KarantinaDilepas` (terindeks amil baru + pemilik, data
  0,5 ETH + hash bukti persis), karantina 0, saldo bersih tepat
  1,1 ETH, saldo kontrak tetap 1,1 ETH (hanya pindah catatan),
  pelepasan kedua ditolak, pemilik menarik penuh 1,1 ETH dan
  saldo kontrak akhir tepat 0.
- Program sumber tanpa `bismillah` ditolak compiler.

## Batas jujur subset ini

- **Subset kecil, disengaja.** Hanya: deklarasi `amanah ...: peta`
  dan `amanah ...: alamat` (skalar storage, diisi pen-deploy oleh
  init code), ayat dengan parameter `alamat`/`angka`, penugasan
  peta `+ nilai` / `± parameter` / `± peta[kunci]`, penugasan
  skalar dari nilai alamat (`amil = amil_baru`), penjaga
  `jika ... maka: gagal` (bentuk `x == 0` termasuk
  `peta[kunci] == 0`, `hash_bukti == 0`, dan `amil_baru == 0`;
  `x > peta[pengirim]`; dan `pengirim != amil`), `kirim(pengirim, x)`,
  `hisab Nama(...)` (argumen boleh ekspresi peta), dan
  `kembali peta[pengirim]` / `kembali amil`. Di luar itu compiler
  menolak dengan galat yang jelas — bukan diam-diam salah. Tanpa
  variabel lokal, codegen-nya boros (runtime 1034 byte) tapi langsung.
- **Amil tunggal tetap titik kepercayaan.** Amil awal = pen-deploy
  (deploy dari alamat amil yang memang dipercaya; tidak ada argumen
  constructor untuk amil terpisah), dan rotasi hanya bisa dilakukan
  amil yang sedang menjabat — tidak ada multisig/syura banyak
  pihak, timelock, atau pemulihan bila kunci amil hilang/dicuri
  (pencuri kunci amil bisa merotasi ke dirinya dan melepas
  karantina, walau dana tetap hanya bisa pindah ke saldo bersih
  pemiliknya). Pelepasan selalu seluruh karantina sekaligus.
  **Hash bukti hanya dicatat di hisab, tidak diverifikasi di
  rantai**: bytecode menolak hash nol dan mencatatnya persis,
  tetapi kebenaran dokumen tabayyun di balik hash itu tetap
  urusan di luar rantai. Kepercayaan pada amil untuk tabayyun
  tetap ada — yang dibatasi bytecode hanyalah tujuannya dan
  catatannya.
- Belum ada: zakat/waris on-chain (masih di model `vault.ones` dan
  jembatan/referensi Solidity; kadar/nisabnya dari hadits dan
  cakupannya sederhana — bukan fatwa, lihat `docs/hadits.md`),
  ERC-20, string/
  bytes dinamis, loop, dan pemanggilan antar-kontrak selain `kirim`.
- Compiler berjalan di atas runtime bootstrap THE ONES dan lambat
  (~20 detik untuk vault-mini, hampir semuanya Keccak dalam bahasa
  tanpa operator bit). Bytecode-nya sendiri kecil dan langsung.
- **Belum diaudit, tidak di-deploy ke rantai mana pun, jangan dipakai
  untuk dana sungguhan.** Bukti di sini anvil lokal saja.

`AmanahVault.sol` tetap disimpan hanya sebagai jembatan/referensi
pembanding aturan yang sama dalam bahasa jembatan — bukan jalur
utama, bukan produk, belum diaudit, tidak di-deploy, dan bukan untuk
dana nyata; jalur utama sekarang `.ones` → bytecode.
