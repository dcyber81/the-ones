# Kripto THE ONES

THE ONES diaplikasikan ke sistem kripto: vault amanah yang aturannya
ditegakkan mesin — titipan hanya keluar ke pemiliknya, dana asing
dikarantina sampai tabayyun, zakat dan waris pecahan eksak, semua
tercatat hisab.

- `vault.ones` — model kerja dalam THE ONES murni. Jalankan dari
  root repo: `python3 theones.py kripto/vault.ones`
- `vault-mini.ones` + `evm/compiler-evm.ones` — compiler dalam THE
  ONES yang mengubah program vault langsung menjadi bytecode EVM,
  tanpa Solidity (rantai berbicara bytecode, bukan Solidity).
  Jalankan: `python3 theones.py kripto/evm/compiler-evm.ones kripto/vault-mini.ones`
- `AmanahVault.sol` — implementasi referensi Solidity dari aturan
  yang sama, disimpan sebagai pembanding. **Belum diaudit, tidak
  di-deploy ke mana pun, jangan dipakai untuk dana sungguhan.**
- Penjelasan lengkap: `../docs/kripto.md` dan `../docs/kripto-evm.md`
- Tes: `python3 tests/test_kripto.py` dan `python3 tests/test_evm.py`
  (deploy + skenario di anvil lokal)
