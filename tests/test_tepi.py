#!/usr/bin/env python3
"""Tes tepi & regresi ekstrem THE ONES — fondasi stabilitas.

Setiap kasus harus berakhir salah satu dari dua cara yang
terprediksi: hasil benar, atau galat anggun berbahasa Indonesia
dengan nomor baris/petunjuk. Tidak boleh crash (traceback Python),
tidak boleh hang (semua jalan diberi timeout).

Jalankan:  python3 tests/test_tepi.py
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTERPRETER = ROOT / "theones.py"

lolos = 0
gagal = 0


def cek(nama, kondisi, detail=""):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}  {detail}")


def jalankan(sumber, env=None, timeout=20):
    """Jalankan sumber .ones di folder sementara; kembalikan
    (kode, stdout, stderr). Timeout = hang = kegagalan tes."""
    with tempfile.TemporaryDirectory() as tmp:
        jalur = Path(tmp) / "uji.ones"
        jalur.write_text(sumber, encoding="utf-8")
        lingkungan = dict(os.environ)
        lingkungan.pop("THEONES_HISAB_KEY", None)
        if env:
            lingkungan.update(env)
        try:
            hasil = subprocess.run(
                [sys.executable, str(INTERPRETER), str(jalur)],
                capture_output=True, text=True, timeout=timeout,
                env=lingkungan, cwd=tmp)
            return hasil.returncode, hasil.stdout, hasil.stderr
        except subprocess.TimeoutExpired:
            return None, "", "TIMEOUT (hang)"


def program(badan, niat="uji tepi"):
    baris = "\n".join("        " + b for b in badan.splitlines())
    return (f'bismillah\nniat: "{niat}"\n\nsurah Uji:\n'
            f"    ayat utama:\n{baris}\n")


def tanpa_traceback(stderr):
    return "Traceback" not in stderr


print("== Angka raksasa & pecahan eksak ==")
kode, keluar, galat = jalankan(program(
    "ucap(123456789012345678901234567890 * 98765432109876543210)"))
cek("perkalian raksasa eksak",
    kode == 0 and "12193263113702179522496570642237463801111263526900"
    in keluar, keluar + galat)

kode, keluar, galat = jalankan(program(
    "ucap(1/3 + 1/6)\nucap(1000000000000 * 1/40)"))
cek("pecahan eksak tanpa pembulatan",
    kode == 0 and "1/2" in keluar and "25000000000" in keluar,
    keluar + galat)

kode, keluar, galat = jalankan(program("ucap(2 * 3 * 5 * 7 * 11 * 13)"))
cek("rantai perkalian", kode == 0 and "30030" in keluar, keluar + galat)

print("== Batas langkah: loop tak berujung tidak hang ==")
kode, keluar, galat = jalankan(
    program("ulangi selama benar:\n    x = 1"),
    env={"THEONES_BATAS_LANGKAH": "5000"})
cek("loop selama benar berhenti oleh batas langkah",
    kode == 1 and "Batas langkah" in galat and tanpa_traceback(galat),
    galat)

kode, keluar, galat = jalankan(
    program("ulangi 999999999 kali:\n    x = 1"),
    env={"THEONES_BATAS_LANGKAH": "5000"})
cek("ulangi kali raksasa berhenti oleh batas langkah",
    kode == 1 and "Batas langkah" in galat, galat)

kode, keluar, galat = jalankan(
    program("tawakkal:\n    ulangi selama benar:\n        x = 1\n"
            "jika_gagal e:\n    ucap(\"tertangkap\")\n"
            "ucap(\"lanjut\")"),
    env={"THEONES_BATAS_LANGKAH": "5000"})
cek("galat batas TIDAK ditangkap tawakkal",
    kode == 1 and "Batas langkah" in galat
    and "tertangkap" not in keluar and "lanjut" not in keluar,
    keluar + galat)

kode, keluar, galat = jalankan(
    program("total = 0\nulangi 1000 kali:\n    total = total + 1\n"
            "ucap(total)"),
    env={"THEONES_BATAS_LANGKAH": "100000"})
cek("loop sah di bawah batas tetap jalan",
    kode == 0 and "1000" in keluar, keluar + galat)

print("== Batas rekursi ==")
kode, keluar, galat = jalankan(
    'bismillah\nniat: "rekursi"\n\nsurah Uji:\n'
    "    ayat turun(n):\n"
    "        kembali turun(n + 1)\n"
    "    ayat utama:\n"
    "        ucap(turun(0))\n",
    env={"THEONES_BATAS_REKURSI": "200"})
cek("rekursi tanpa syarat berhenti: galat anggun",
    kode == 1 and "Rekursi ayat terlalu dalam" in galat
    and tanpa_traceback(galat), galat)

kode, keluar, galat = jalankan(
    'bismillah\nniat: "faktorial"\n\nsurah Uji:\n'
    "    ayat faktorial(n):\n"
    "        jika n <= 1 maka:\n"
    "            kembali 1\n"
    "        kembali n * faktorial(n - 1)\n"
    "    ayat utama:\n"
    "        ucap(faktorial(20))\n")
cek("rekursi sah dalam tetap benar",
    kode == 0 and "2432902008176640000" in keluar, keluar + galat)

print("== Program kosong & struktur rusak ==")
for nama, sumber in [
        ("berkas kosong", ""),
        ("hanya bismillah", "bismillah\n"),
        ("tanpa niat", "bismillah\n\nsurah Uji:\n    ayat utama:\n"
                       "        ucap(1)\n"),
        ("niat kosong", 'bismillah\nniat: ""\n\nsurah Uji:\n'
                        "    ayat utama:\n        ucap(1)\n"),
        ("bismillah bukan baris pertama",
         'niat: "x"\nbismillah\n\nsurah Uji:\n    ayat utama:\n'
         "        ucap(1)\n")]:
    kode, keluar, galat = jalankan(sumber)
    cek(f"{nama} ditolak anggun",
        kode == 1 and tanpa_traceback(galat) and galat.strip() != "",
        galat)

print("== Unicode ==")
kode, keluar, galat = jalankan(program(
    'ucap("Assalamualaikum 🌙 — بِسْمِ ٱللَّٰهِ")\n'
    'teks_arab = "ٱقْرَأْ"\nucap(panjang(teks_arab))'))
cek("unicode Arab + emoji utuh",
    kode == 0 and "🌙" in keluar and "بِسْمِ" in keluar,
    keluar + galat)

print("== Sintaks rusak: galat berbaris + petunjuk, bukan traceback ==")
for nama, badan in [
        ("kurung tak tertutup", "ucap(1"),
        ("operator menggantung", "x = 1 +"),
        ("variabel tak dikenal", "ucap(tidak_ada)"),
        ("bagi nol", "ucap(1 / 0)"),
        ("indeks di luar daftar", "d = [1, 2]\nucap(d[9])"),
        ("panggil bukan ayat", "x = 5\nucap(x())"),
        ("argumen kurang", "ucap(panjang())")]:
    kode, keluar, galat = jalankan(program(badan))
    cek(f"sintaks/semantik rusak: {nama}",
        kode == 1 and "Baris" in galat and tanpa_traceback(galat),
        galat)

kode, keluar, galat = jalankan(program(
    "nama = \"Miftah\"\nucap(namaa)"))
cek("saran ejaan variabel mirip",
    kode == 1 and "Maksudmu 'nama'" in galat, galat)

print("== Daftar besar & bersarang ==")
kode, keluar, galat = jalankan(program(
    "d = []\n"
    "ulangi 10000 kali:\n"
    "    d = tambah(d, 1)\n"
    "ucap(panjang(d))"))
cek("daftar 10.000 elemen", kode == 0 and "10000" in keluar,
    keluar + galat)

kode, keluar, galat = jalankan(program(
    'amanah titipan = {"a": [1, [2, [3]]]}\n'
    "ucap(titipan[\"a\"][1][1][0])"))
cek("kamus/daftar bersarang dalam amanah terbaca",
    kode == 0 and keluar.strip().startswith("3"), keluar + galat)

print("== Tawakkal tetap menangkap galat biasa ==")
kode, keluar, galat = jalankan(program(
    "tawakkal:\n    ucap(1 / 0)\n"
    "jika_gagal e:\n    ucap(\"tertangkap\")\n"
    "ucap(\"lanjut\")"))
cek("bagi nol tertangkap, program lanjut",
    kode == 0 and "tertangkap" in keluar and "lanjut" in keluar,
    keluar + galat)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
