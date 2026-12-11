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
# -> 0x6101dd600e600039... (491 byte: 14 byte init + 477 byte runtime)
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
- ETH yang masuk tanpa catatan (tanpa selector, termasuk transfer
  polos) ditolak `REVERT`: hisab tidak boleh ada yang lolos.
- Fungsi tidak terbayar menolak ETH terlampir; fungsi terbayar
  menolak nilai nol; selector asing ditolak.
- Setiap perubahan keadaan memancarkan event hisab.

## Bukti: deploy + skenario di anvil lokal

`python3 tests/test_evm.py` — **30 pemeriksaan lolos** (semua lokal,
rantai publik tidak disentuh):

- Kompilasi menghasilkan 491 byte (runtime 477 byte); kelima selector
  dan ketiga topic hisab cocok dengan perhitungan Keccak independen.
- Deploy ke anvil lokal berhasil (gas deploy 155.736).
- `setor_bersih` 1 ETH → saldo 1 ETH, event `SetorBersih` tercatat.
- `setor_asing` 0,5 ETH dari akun lain → karantina 0,5 ETH, saldo
  bersih tidak berubah, event 3 topic.
- `tarik` 0,4 ETH oleh pemilik → saldo 0,6 ETH.
- Ditolak (revert): tarik oleh bukan pemilik/saldo nol, tarik
  melebihi saldo, tarik nol, setor tanpa nilai, ETH polos tanpa
  catatan, selector asing, tarik sambil melampirkan ETH.
- Saldo kontrak akhir tepat 1,1 ETH (0,6 bersih + 0,5 karantina).
- Program sumber tanpa `bismillah` ditolak compiler.

## Batas jujur subset ini

- **Subset kecil, disengaja.** Hanya: deklarasi `amanah ...: peta`,
  ayat dengan parameter `alamat`/`angka`, penugasan peta
  `+ nilai` / `- parameter`, penjaga `jika ... maka: gagal`
  (bentuk `x == 0` dan `x > peta[pengirim]`), `kirim(pengirim, x)`,
  `hisab Nama(...)`, dan `kembali peta[pengirim]`. Di luar itu
  compiler menolak dengan galat yang jelas — bukan diam-diam salah.
- Belum ada: zakat/waris on-chain (masih di model `vault.ones` dan
  jembatan/referensi Solidity; kadar/nisabnya dari hadits dan
  cakupannya sederhana — bukan fatwa, lihat `docs/hadits.md`),
  pelepasan karantina oleh amil, ERC-20, string/
  bytes dinamis, loop, dan pemanggilan antar-kontrak selain `kirim`.
- Compiler berjalan di atas runtime bootstrap THE ONES dan lambat
  (~13 detik untuk vault-mini, hampir semuanya Keccak dalam bahasa
  tanpa operator bit). Bytecode-nya sendiri kecil dan langsung.
- **Belum diaudit, tidak di-deploy ke rantai mana pun, jangan dipakai
  untuk dana sungguhan.** Bukti di sini anvil lokal saja.

`AmanahVault.sol` tetap disimpan hanya sebagai jembatan/referensi
pembanding aturan yang sama dalam bahasa jembatan — bukan jalur
utama, bukan produk, belum diaudit, tidak di-deploy, dan bukan untuk
dana nyata; jalur utama sekarang `.ones` → bytecode.
