#!/usr/bin/env python3
"""Tes kompiler ke-C (sistem/ke-c/kompilasi.py): subset .ones -> C99
-> biner native.

Mengompilasi examples/sapa.ones, examples/refrain.ones, dan
sistem/contoh/waris-mini.ones ke C di direktori sementara,
membangunnya dengan cc (lewat --bangun), menjalankan binernya, dan
memastikan baris keluaran kuncinya. Juga memastikan konstruk di luar
subset ditolak sebagai galat kompilasi yang menyebut konstruk dan
barisnya, tanpa berkas C yang tertinggal.

Bila cc tidak ada, bagian biner dilewati dengan anggun (penolakan
subset dan pembangkitan C tetap diuji).

Jalankan dari root repo:  python3 tests/test_ke_c.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KOMPILASI = ROOT / "sistem" / "ke-c" / "kompilasi.py"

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


def jalankan(args, cwd=None):
    hasil = subprocess.run(
        [sys.executable, str(KOMPILASI)] + [str(a) for a in args],
        capture_output=True, text=True, timeout=120, cwd=cwd)
    return hasil.returncode, hasil.stdout, hasil.stderr


def bangun_dan_jalankan(tmp, sumber, nama):
    """Kompilasi sumber (Path .ones) -> C + biner di tmp, jalankan.
    Mengembalikan (kode_kompilasi, stderr_kompilasi, kode_biner,
    stdout_biner)."""
    jalur_c = tmp / f"{nama}.c"
    jalur_biner = tmp / nama
    kode, _, galat = jalankan(
        [sumber, "-o", jalur_c, "--bangun", jalur_biner])
    if kode != 0:
        return kode, galat, None, ""
    hasil = subprocess.run(
        [str(jalur_biner)], capture_output=True, text=True, timeout=30)
    return kode, galat, hasil.returncode, hasil.stdout


print("== ke-C: subset .ones -> C99 -> biner native ==")
cek("kompilasi.py ada", KOMPILASI.is_file())
ada_cc = shutil.which("cc") is not None
if not ada_cc:
    print("  LEWATI cc tidak ditemukan; bagian biner dilewati")

CONTOH = [
    ("sapa", ROOT / "examples" / "sapa.ones", [
        "Assalamualaikum, Miftah",
        "=== HISAB ===",
        "1. sapa selesai",
    ]),
    ("refrain", ROOT / "examples" / "refrain.ones", [
        "Nikmat: mata yang melihat",
        "Nikmat: rezeki hari ini",
        "1. menghitung nikmat selesai",
    ]),
    ("waris-mini", ROOT / "sistem" / "contoh" / "waris-mini.ones", [
        "Harta waris: Rp120000000",
        "Istri (1/8): Rp15000000",
        "Ibu (1/6): Rp20000000",
        "Anak laki-laki (sisa): Rp85000000",
        "Timbangan lurus: total bagian sama dengan harta.",
        "1. waris mini selesai di VM",
    ]),
]

with tempfile.TemporaryDirectory(prefix="theones-ke-c-tes-") as tmp_str:
    tmp = Path(tmp_str)

    for nama, sumber, baris_kunci in CONTOH:
        jalur_c = tmp / f"{nama}.c"
        kode, _, galat = jalankan([sumber, "-o", jalur_c])
        cek(f"{nama}: kompilasi ke C berhasil",
            kode == 0 and jalur_c.is_file(), f"kode={kode} galat={galat!r}")
        if jalur_c.is_file():
            isi_c = jalur_c.read_text(encoding="utf-8")
            cek(f"{nama}: C memuat niat sebagai komentar + Pecahan",
                "/* niat:" in isi_c and "typedef struct" in isi_c
                and "Pecahan" in isi_c)
        if not ada_cc:
            continue
        kode, galat, kode_biner, keluar = bangun_dan_jalankan(
            tmp, sumber, nama)
        cek(f"{nama}: --bangun berhasil tanpa peringatan cc",
            kode == 0 and galat == "",
            f"kode={kode} stderr={galat!r}")
        cek(f"{nama}: biner keluar 0", kode_biner == 0,
            f"kode={kode_biner}")
        for baris in baris_kunci:
            cek(f"{nama}: keluaran memuat {baris!r}",
                baris in keluar.splitlines(),
                f"keluaran={keluar!r}")
        if nama == "refrain":
            cek("refrain: refrain tercetak 5 kali",
                keluar.count(
                    "Fabiayyi ala'i rabbikuma tukadzdziban") == 5,
                f"keluaran={keluar!r}")
        cek(f"{nama}: hisab native tanpa sufiks waktu/hash",
            all("[" not in b for b in keluar.splitlines()
                if b.startswith("1. ")),
            f"keluaran={keluar!r}")

    # Pecahan eksak + cabang + ulangi selama/kali + tabayyun kosong:
    # program kecil di luar contoh repo, hasil dihitung tangan.
    uji = tmp / "uji.ones"
    uji.write_text(
        "bismillah\n"
        "niat: \"uji subset ke-C\"\n"
        "\n"
        "surah Uji:\n"
        "    ayat utama:\n"
        "        amanah kosong = \"\"\n"
        "        jika tabayyun(kosong) maka:\n"
        "            ucap(\"terisi\")\n"
        "        selain jika 1 / 3 + 1 / 6 == 1 / 2 maka:\n"
        "            ucap(\"setengah eksak: \" + teks(1 / 8))\n"
        "        selain:\n"
        "            ucap(\"miring\")\n"
        "        x = 0\n"
        "        ulangi selama x < 3:\n"
        "            x = x + 1\n"
        "        ulangi 2 kali:\n"
        "            ucap(\"kali \" + teks(x))\n"
        "        hisab.catat(\"uji selesai\")\n",
        encoding="utf-8")
    if ada_cc:
        kode, galat, kode_biner, keluar = bangun_dan_jalankan(
            tmp, uji, "uji")
        cek("uji: bangun+jalan berhasil",
            kode == 0 and kode_biner == 0,
            f"kode={kode}/{kode_biner} galat={galat!r}")
        cek("uji: 1/3+1/6 == 1/2 eksak dan 1/8 tercetak p/q",
            "setengah eksak: 1/8" in keluar.splitlines(),
            f"keluaran={keluar!r}")
        cek("uji: ulangi selama+kali menghasilkan x=3 dua kali",
            keluar.count("kali 3") == 2, f"keluaran={keluar!r}")
        cek("uji: hisab bernomor di akhir",
            keluar.rstrip().endswith("1. uji selesai"),
            f"keluaran={keluar!r}")

    # Di luar subset: kamus harus ditolak menyebut konstruk + baris,
    # kode keluar bukan-nol, dan tidak ada berkas C tertinggal.
    tolak = tmp / "tolak.ones"
    tolak.write_text(
        "bismillah\n"
        "niat: \"di luar subset\"\n"
        "\n"
        "surah Tolak:\n"
        "    ayat utama:\n"
        "        k = {\"a\": 1}\n"
        "        ucap(\"tidak akan sampai sini\")\n",
        encoding="utf-8")
    jalur_c_tolak = tmp / "tolak.c"
    kode, _, galat = jalankan([tolak, "-o", jalur_c_tolak])
    cek("tolak: kamus ditolak dengan kode keluar bukan-nol",
        kode != 0, f"kode={kode}")
    cek("tolak: pesan menyebut konstruk dan barisnya",
        "kamus" in galat and "Baris 6" in galat, f"galat={galat!r}")
    cek("tolak: berkas C tidak ditulis saat kompilasi gagal",
        not jalur_c_tolak.exists())

    # Impor juga di luar subset.
    tolak2 = tmp / "tolak2.ones"
    tolak2.write_text(
        "bismillah\n"
        "niat: \"di luar subset\"\n"
        "\n"
        "surah Tolak:\n"
        "    ayat utama:\n"
        "        impor \"modul.ones\"\n",
        encoding="utf-8")
    kode, _, galat = jalankan([tolak2, "-o", tmp / "tolak2.c"])
    cek("tolak: impor ditolak menyebut konstruk dan barisnya",
        kode != 0 and "impor" in galat and "Baris 6" in galat,
        f"kode={kode} galat={galat!r}")

print(f"\n{lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
