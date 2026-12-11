# Berkontribusi ke THE ONES

Assalamualaikum, terima kasih sudah mau membantu. THE ONES adalah gagasan
Miftahul Amin (Miftah): bahasa pemrograman yang dibangun dari
prinsip-prinsip Al-Qur'an. Kontribusi yang sejalan dengan prinsip itu
sangat diterima.

## Prinsip kontribusi

1. **Niat yang jelas** — jelaskan tujuan perubahanmu di issue/PR.
2. **Tabayyun** — klaim harus bisa diverifikasi: sertakan contoh program
   dan keluaran sebenarnya, bukan dugaan.
3. **Amanah** — jangan mengubah perilaku bahasa diam-diam; perubahan
   yang mematahkan program lama harus dibahas dulu.
4. **Hisab** — setiap fitur baru disertai tes di `tests/run_tests.py`
   dan catatan di `CHANGELOG.md`.
5. **Ihsan** — kode rapi, pesan galat berbahasa Indonesia yang membantu.

## Cara mulai

```bash
python3 theones.py examples/sapa.ones   # coba bahasanya
python3 tests/run_tests.py              # pastikan semua tes lolos
```

Interpreter hanya memakai Python 3 stdlib — tidak ada dependensi.
Jaga tetap begitu kecuali ada alasan sangat kuat.

## Yang paling dibutuhkan

- Contoh program baru di `examples/` (terutama pendidikan & zakat/waris).
- Perbaikan pesan galat dan dokumentasi (`docs/belajar.md`).
- Tes untuk kasus tepi interpreter.
- Syntax highlighting / formatter untuk editor.
- Terjemahan dokumentasi (Inggris/Arab).

## Aturan main

- Satu PR satu perubahan yang jelas.
- Tes harus lolos: `python3 tests/run_tests.py`.
- Kata kunci baru harus punya akar konsep yang jelas dan dibahas di
  issue terlebih dahulu — bahasa ini tumbuh dari prinsip, bukan tren.
- Rujukan ayat wajib diverifikasi surah:ayat-nya sebelum ditulis.
  Rujukan hadits menyebut kitab dan perawi masyhurnya (mis. Bukhari,
  Muslim, Abu Dawud) tanpa mengarang nomor hadits; bila derajat atau
  tafsirnya diperbincangkan, nyatakan itu. Materi fiqh (zakat, waris,
  ibadah, muamalah) selalu disertai batas cakupan dan keterangan
  bukan fatwa/tafsir — lihat `docs/hadits.md`.
