# Kripto THE ONES

THE ONES diaplikasikan ke sistem kripto: vault amanah yang aturannya
ditegakkan mesin — titipan hanya keluar ke pemiliknya, dana asing
dikarantina sampai tabayyun, zakat dan waris pecahan eksak, semua
tercatat hisab.

**Bingkai jujur:** seluruh isi folder ini model/referensi belajar,
bukan fatwa dan bukan klaim "sesuai syariah". Kesempurnaan milik
Al-Qur'an; implementasi ini usaha manusia yang bisa keliru. Tidak
ada yang di-deploy ke rantai mana pun untuk dana sungguhan (tes
hanya di anvil lokal), belum diaudit, dan desainnya sengaja tanpa
riba, gharar, judi/maysir, yield janji, undian, atau leverage.
Perkara zakat/waris sungguhan konsultasikan ke ulama/amil dan ahli
faraidh. Angka yang dipakai model: zakat mal 1/40 bila mencapai
nisab 85 gram emas dan haul; waris skenario istri+ibu+anak
laki-laki = istri 1/8, ibu 1/6, anak laki-laki sisa (tanpa anak
istri 1/4) — lihat QS. An-Nisa 4:11-12, dengan utang/wasiat
diselesaikan lebih dulu.

- `vault.ones` — model kerja dalam THE ONES murni. Jalankan dari
  root repo: `python3 theones.py kripto/vault.ones`
- `vault-mini.ones` + `evm/compiler-evm.ones` — compiler dalam THE
  ONES yang mengubah program vault langsung menjadi bytecode EVM,
  tanpa Solidity (rantai berbicara bytecode, bukan Solidity).
  Bytecode hasil kompilasi tetap referensi belajar: jangan
  di-deploy untuk dana sungguhan.
  Jalankan: `python3 theones.py kripto/evm/compiler-evm.ones kripto/vault-mini.ones`
- `AmanahVault.sol` — implementasi referensi Solidity (jembatan/
  pembanding saja, bukan jalur utama dan bukan fatwa) dari aturan
  yang sama. **Belum diaudit, tidak di-deploy ke mana pun, jangan
  dipakai untuk dana sungguhan.**
- Penjelasan lengkap: `../docs/kripto.md` dan `../docs/kripto-evm.md`
- Tes: `python3 tests/test_kripto.py` dan `python3 tests/test_evm.py`
  (deploy + skenario di anvil lokal)
