#!/usr/bin/env python3
"""Tes mode --tafsir dan debugger THE ONES.

Jalankan: python3 tests/test_tooling_baru.py
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
lolos = gagal = 0


def cek(nama, kondisi):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}")


def jalan(perintah, masukan=None):
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as tmp:
        env["THEONES_HISAB_LOG"] = str(Path(tmp) / "hisab.log")
        hasil = subprocess.run(
            perintah, input=masukan, capture_output=True, text=True,
            cwd=AKAR, env=env, timeout=60)
    return hasil


print("== Mode --tafsir ==")
h = jalan([sys.executable, "theones.py", "--tafsir",
           "examples/sapa.ones"])
cek("--tafsir sapa exit 0", h.returncode == 0)
cek("--tafsir menyebut niat", "menyapa dengan baik" in h.stdout)
cek("--tafsir menyebut amanah nama",
    "amanah 'nama'" in h.stdout)
cek("--tafsir menyebut gerbang tabayyun baris 8",
    "Gerbang tabayyun: baris 8" in h.stdout)
cek("--tafsir menyebut titik hisab",
    "Titik hisab.catat: baris 12" in h.stdout)
cek("--tafsir TIDAK menjalankan program",
    "Assalamualaikum, Miftah\n===" not in h.stdout
    and "TIDAK dijalankan" in h.stdout)

h = jalan([sys.executable, "alat/tafsir.py", "examples/amanah.ones"])
cek("tafsir amanah: sumber haram terdeteksi",
    "Sumber data haram" in h.stdout and "haram()" in h.stdout)
cek("tafsir amanah: tabayyun dengan pemeriksa",
    "dengan pemeriksa" in h.stdout)
cek("tafsir amanah: taubat konteks html",
    'konteks "html"' in h.stdout)

h = jalan([sys.executable, "theones.py", "--tafsir"])
cek("--tafsir tanpa berkas exit 2", h.returncode == 2)

print("== Debugger ==")
h = jalan([sys.executable, "alat/debug.py", "examples/sapa.ones"],
          masukan="b 9\njalan\nlihat nama\nvariabel\njalan\n")
cek("debugger exit 0", h.returncode == 0)
cek("debugger berhenti di pernyataan pertama (baris 7)",
    "berhenti di baris 7" in h.stdout)
cek("debugger breakpoint baris 9 kena",
    "berhenti di baris 9" in h.stdout)
cek("debugger lihat nama: amanah + halal",
    "nama = Miftah [amanah, halal]" in h.stdout)
cek("program tetap jalan sampai selesai",
    "Assalamualaikum, Miftah" in h.stdout)

h = jalan([sys.executable, "alat/debug.py", "examples/sapa.ones"],
          masukan="langkah\nlangkah\nkeluar\n")
cek("debugger langkah + keluar bersih",
    h.returncode == 0 and "sesi dihentikan" in h.stdout)

h = jalan([sys.executable, "alat/debug.py", "examples/refrain.ones"],
          masukan="jalan\n")
cek("debugger EOF tidak menggantung, program selesai",
    h.returncode == 0 and "rezeki hari ini" in h.stdout)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
