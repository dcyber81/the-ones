# Kebijakan Versi THE ONES — semantic versioning & kompatibilitas

THE ONES memakai **semantic versioning** `MAYOR.MINOR.PATCH`
(mis. `1.2.3`), dinyatakan di `VERSI` dalam `theones.py`,
`python3 theones.py --version`, dan `CHANGELOG.md`.

## Arti setiap angka

- **PATCH** (1.0.x): perbaikan bug dan dokumentasi. Tidak mengubah
  perilaku program yang sah menurut spesifikasi inti
  (`docs/spesifikasi-inti-1.0.md`), kecuali perilaku lama itu
  sendiri adalah bug terhadap spesifikasi — dan itu dicatat
  eksplisit di CHANGELOG.
- **MINOR** (1.x.0): fitur baru yang **kompatibel mundur** —
  kata kunci/fungsi/pustaka baru, pesan galat lebih baik, batas
  eksekusi lebih longgar. Program lama yang sah tetap berjalan
  dengan hasil yang sama.
- **MAYOR** (x.0.0): perubahan yang boleh mematahkan kompatibilitas
  inti. Hanya di sini perilaku beku spesifikasi inti boleh berubah,
  dan spesifikasi inti baru diterbitkan sebagai
  `docs/spesifikasi-inti-<mayor>.0.md`.

Selama masih **0.x**, bahasa berada dalam masa pembentukan:
perubahan minor boleh mematahkan, tetapi setiap pematahan wajib
dicatat di CHANGELOG dengan contoh migrasi. Spesifikasi inti 1.0
sudah dibekukan sebagai target; rilis 1.0.0 dinyatakan bila
checklist `docs/checklist-stabilitas.md` inti terpenuhi.

## Janji kompatibilitas mundur

1. Program yang sah menurut spesifikasi inti mayor berjalan
   **harus** menghasilkan keluaran yang sama (selain timestamp dan
   hash hisab) pada semua rilis minor/patch mayor yang sama.
2. Contoh di `examples/`, pustaka di `pustaka/`, dan aplikasi di
   `aplikasi/` adalah bagian dari janji itu: CI menjalankan
   semuanya; kegagalan salah satunya memblokir rilis.
3. Fitur yang **belum beku** (kelas, jaringan, compiler EVM/C,
   bytecode, pustaka domain) boleh berubah pada rilis minor,
   selalu dengan catatan CHANGELOG.

## Proses deprecation (penghapusan bertahap)

Tidak ada fitur beku yang dihapus diam-diam. Urutannya:

1. **Diumumkan usang** di CHANGELOG rilis minor, dengan penggantinya.
2. Runtime memberi **peringatan** saat fitur usang dipakai, selama
   sekurang-kurangnya satu rilis minor penuh.
3. Fitur hanya benar-benar dihapus pada **rilis mayor** berikutnya.
4. Pengecualian: celah keamanan yang membahayakan (mis. bypass
   halal/haram seperti `halal()` pada v0.4) boleh ditutup segera
   pada rilis mana pun, dengan penjelasan terbuka di CHANGELOG —
   amanah atas keamanan pengguna di atas kompatibilitas.

## Rilis

- Setiap rilis: entri CHANGELOG, tag git `vMAYOR.MINOR.PATCH`,
  seluruh suite tes hijau di CI (`.github/workflows/tes.yml`).
- Versi bahasa, versi spesifikasi inti, dan versi pustaka domain
  bergerak bersama dalam satu nomor versi repo.
