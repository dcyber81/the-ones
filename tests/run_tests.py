#!/usr/bin/env python3
"""Tes THE ONES: contoh program + kasus galat.

Jalankan dari root repo:  python3 tests/run_tests.py
"""

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTERPRETER = ROOT / "theones.py"

lolos = 0
gagal = 0


def jalankan_file(path):
    hasil = subprocess.run(
        [sys.executable, str(INTERPRETER), str(path)],
        capture_output=True, text=True, timeout=30)
    return hasil.returncode, hasil.stdout, hasil.stderr


def jalankan_sumber(sumber):
    with tempfile.NamedTemporaryFile(
            "w", suffix=".ones", delete=False, encoding="utf-8") as f:
        f.write(sumber)
        path = f.name
    try:
        return jalankan_file(path)
    finally:
        Path(path).unlink(missing_ok=True)


def cek(nama, kondisi, detail=""):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}  {detail}")


print("== Contoh program ==")
harapan = {
    "sapa.ones": ["Assalamualaikum, Miftah", "=== HISAB ==="],
    "waris.ones": ["Istri (1/8): Rp15000000", "Ibu (1/6): Rp20000000",
                   "Anak laki-laki (sisa): Rp85000000",
                   "Timbangan lurus"],
    "refrain.ones": ["Fabiayyi ala'i rabbikuma tukadzdziban",
                     "Nikmat: rezeki hari ini"],
    "amanah.ones": ["Kiriman belum terverifikasi", "Pesan aman:",
                    "Tertangkap tawakkal:", "=== HISAB ==="],
    "belajar-01.ones": ["Assalamualaikum!", "Namaku Fatimah",
                        "Cita-citaku: hafizah dan programmer"],
    "belajar-02.ones": ["MasyaAllah, hafalanmu sudah 7 surah!",
                        "Subhanallah", "- Al-Fatihah"],
    "belajar-03.ones": ["Kabar belum terverifikasi",
                        "Temanku ada 3: Aisyah, Maryam, Khadijah"],
    "impor-utama.ones": ["Assalamualaikum, Miftah!",
                         "Assalamualaikum, para pembelajar THE ONES!"],
}
for nama_file, potongan in harapan.items():
    kode, keluar, galat = jalankan_file(ROOT / "examples" / nama_file)
    cek(f"{nama_file} berjalan (exit 0)", kode == 0, galat.strip())
    for p in potongan:
        cek(f"{nama_file} memuat {p!r}", p in keluar)

print("== Kasus galat ==")
kasus = [
    ("tanpa bismillah ditolak",
     'niat: "uji"\nsurah Uji:\n    ayat utama:\n        ucap("hai")\n',
     "bismillah"),
    ("tanpa niat ditolak",
     'bismillah\nsurah Uji:\n    ayat utama:\n        ucap("hai")\n',
     "niat"),
    ("amanah tidak boleh diubah",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        amanah x = 1\n        x = 2\n',
     "amanah"),
    ("data haram tidak boleh diucapkan",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        ucap(haram("kotor"))\n',
     "haram"),
    ("data haram tidak boleh masuk amanah halal",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        amanah bersih: halal = haram("kotor")\n',
     "haram"),
    ("variabel belum dideklarasikan",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        ucap(belum_ada)\n',
     "belum dideklarasikan"),
]
for nama, sumber, potongan in kasus:
    kode, keluar, galat = jalankan_sumber(sumber)
    cek(nama, kode != 0 and potongan in galat,
        f"exit={kode} stderr={galat.strip()!r}")

print("== Perilaku bahasa ==")
kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji loop dan fungsi"\nsurah Uji:\n'
    '    ayat kuadrat(n):\n        kembali n * n\n'
    '    ayat utama:\n'
    '        total = 0\n'
    '        ulangi 4 kali:\n            total = total + kuadrat(2)\n'
    '        ucap(total)\n'
    '        i = 0\n'
    '        ulangi selama i < 3:\n            i = i + 1\n'
    '        ucap(i)\n'
    '        jika tabayyun(taubat(haram("x"))) maka:\n'
    '            ucap("terverifikasi")\n')
cek("loop, fungsi, tabayyun+taubat", kode == 0
    and "16" in keluar and "3" in keluar and "terverifikasi" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji tawakkal"\nsurah Uji:\n    ayat utama:\n'
    '        tawakkal:\n            ucap(1 / 0)\n'
    '        jika_gagal galat:\n            ucap("tertangkap: " + galat)\n'
    '        ucap("program lanjut")\n')
cek("tawakkal menangkap galat, program lanjut",
    kode == 0 and "tertangkap:" in keluar and "program lanjut" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

print("== Program kerja ==")
kode, keluar, galat = jalankan_file(ROOT / "kerja" / "audit-minerva.ones")
cek("audit-minerva.ones berjalan (exit 0)", kode == 0, galat.strip())
for p in ["Target: Minerva", "Checklist: 6 dari 7 lolos",
          "1. P1 origin spoof", "Klaim luar belum terverifikasi",
          "=== HISAB ==="]:
    cek(f"audit-minerva.ones memuat {p!r}", p in keluar)

print("== Fitur v0.2 ==")
kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji daftar dan teks"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        d = tambah([1, 2], 3)\n'
    '        ucap(panjang(d))\n'
    '        ucap(gabung(pisah("a,b,c", ","), "-"))\n'
    '        ucap(huruf_besar(rapikan("  salam  ")))\n'
    '        ucap(ganti("halo dunia", "dunia", "THE ONES"))\n'
    '        ucap(potong("Assalamualaikum", 0, 5))\n'
    '        jika mengandung(d, 2) dan mengandung("tabayyun", "bay") maka:\n'
    '            ucap("mengandung ok")\n')
cek("daftar/teks v0.2 (tambah/pisah/gabung/potong/ganti/mengandung)",
    kode == 0 and "3" in keluar and "a-b-c" in keluar
    and "SALAM" in keluar and "halo THE ONES" in keluar
    and "Assal" in keluar and "mengandung ok" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

# impor + baca_berkas butuh berkas sungguhan di direktori yang sama
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "modul.ones").write_text(
        'bismillah\nniat: "modul uji"\nsurah Modul:\n'
        '    ayat ganda(n):\n        kembali n * 2\n'
        '    ayat utama:\n        ucap("utama modul tidak boleh jalan")\n',
        encoding="utf-8")
    (tmp / "data.txt").write_text("isi <berkas> luar", encoding="utf-8")
    (tmp / "utama.ones").write_text(
        'bismillah\nniat: "uji impor dan baca berkas"\nsurah Utama:\n'
        '    impor "modul.ones"\n'
        '    ayat utama:\n'
        '        ucap(ganda(21))\n'
        '        isi = baca_berkas("data.txt")\n'
        '        jika tabayyun(isi) maka:\n'
        '            ucap("SALAH: berkas luar harus haram")\n'
        '        selain:\n'
        '            ucap(taubat(isi))\n',
        encoding="utf-8")
    kode, keluar, galat = jalankan_file(tmp / "utama.ones")
    cek("impor antar-surah + baca_berkas haram lalu taubat",
        kode == 0 and "42" in keluar and "isi berkas luar" in keluar
        and "utama modul tidak boleh jalan" not in keluar
        and "SALAH" not in keluar,
        f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji impor berputar"\nsurah Uji:\n'
    '    impor "tidak-ada.ones"\n'
    '    ayat utama:\n        ucap("hai")\n')
cek("impor berkas tidak ada ditolak",
    kode != 0 and "mengimpor" in galat,
    f"exit={kode} stderr={galat.strip()!r}")

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
