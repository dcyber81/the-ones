# Kripto THE ONES

THE ONES diaplikasikan ke sistem kripto: vault amanah yang aturannya
ditegakkan mesin — titipan hanya keluar ke pemiliknya, dana asing
dikarantina sampai tabayyun, zakat dan waris pecahan eksak, semua
tercatat hisab.

- `vault.ones` — model kerja dalam THE ONES murni. Jalankan dari
  root repo: `python3 theones.py kripto/vault.ones`
- `AmanahVault.sol` — implementasi referensi Solidity dari aturan
  yang sama. **Belum diaudit, tidak di-deploy ke mana pun, jangan
  dipakai untuk dana sungguhan.**
- Penjelasan lengkap: `../docs/kripto.md`
- Tes: `python3 tests/test_kripto.py`
