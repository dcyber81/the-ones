#!/usr/bin/env python3
"""Tes bootstrap v0.5 (lane D): contoh terkompilasi == jalan langsung.

Mengompilasi contoh lewat sistem/compiler.ones (subset v0.5: ayat
berparameter/rekursi, impor pustaka di-inline, daftar/kamus/indeks,
untuk setiap, tawakkal, builtin murni) menjadi .tbc, menjalankannya
di sistem/vm.ones, dan membandingkan keluaran program + isi HISAB
dengan jalan langsung `theones.py contoh.ones`. Normalisasi yang
sah: baris "Niat program:" milik VM, entri HISAB milik VM sendiri,
dan cap waktu/hash HISAB dibuang; sisanya harus sama persis.
Pengecualian yang dicatat: pesan galat yang ditangkap tawakkal di
amanah.ones berbeda redaksi (VM tanpa nomor baris/EN) — diuji
sebagai substring, bukan kesamaan persis.

Juga: theones-vm standalone disalin sendirian ke temp dir di luar
repo lalu menjalankan .tbc hasil kompilasi dari sana, dan program
di luar subset (kelas, atribut/medan) ditolak compiler dengan galat
yang menyebut penghalangnya.

Jalankan dari root repo:  python3 tests/test_v05_bootstrap.py
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VM_STANDALONE = ROOT / "sistem" / "vm-standalone" / "theones-vm"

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


def jalankan(args, cwd=ROOT):
    hasil = subprocess.run(
        [sys.executable, str(ROOT / "theones.py")] + [str(a) for a in args],
        capture_output=True, text=True, timeout=300, cwd=cwd)
    return hasil.returncode, hasil.stdout, hasil.stderr


def normalisasi(keluaran, dari_vm=False):
    badan, hisab, dalam_hisab = [], [], False
    for baris in keluaran.splitlines():
        if baris == "=== HISAB ===":
            dalam_hisab = True
        elif dalam_hisab:
            cocok = re.match(r"\d+\. (.*) \[.*\]$", baris)
            if cocok:
                hisab.append(cocok.group(1))
        else:
            badan.append(baris)
    if dari_vm:
        badan = [b for b in badan if not b.startswith("Niat program: ")]
        hisab = [h for h in hisab
                 if not h.startswith(("VM selesai", "VM berhenti"))]
    return badan, hisab


# (berkas contoh, sama persis?) — amanah: redaksi galat tawakkal beda.
CONTOH = [
    ("examples/sapa.ones", True),
    ("examples/refrain.ones", True),
    ("examples/waris.ones", True),
    ("examples/zakat.ones", True),      # impor pustaka/zakat.ones
    ("examples/hijriah.ones", True),    # impor pustaka + operator //
    ("examples/amanah.ones", False),    # tawakkal + tabayyun pemeriksa
    ("sistem/contoh/evaluator-mini.ones", True),
]

print("== Bootstrap v0.5: terkompilasi (.tbc di VM) == langsung ==")
bytecode_tersimpan = {}
with tempfile.TemporaryDirectory(prefix="theones-tbc-", dir=ROOT) as tmp:
    tmp = Path(tmp)
    for relatif, persis in CONTOH:
        nama = Path(relatif).stem
        kode_c, bytecode, galat_c = jalankan(
            ["sistem/compiler.ones", relatif])
        cek(f"compiler menerima {relatif}",
            kode_c == 0 and bytecode.startswith("BISMILLAH\nNIAT ")
            and "GALAT KOMPILER" not in bytecode,
            f"kode={kode_c} keluar={bytecode[:200]!r} galat={galat_c!r}")
        if "GALAT KOMPILER" in bytecode:
            continue
        bytecode_tersimpan[nama] = bytecode
        berkas_tbc = tmp / f"{nama}.tbc"
        berkas_tbc.write_text(bytecode, encoding="utf-8")
        kode_v, keluar_v, galat_v = jalankan(
            ["sistem/vm.ones", berkas_tbc.relative_to(ROOT)])
        kode_d, keluar_d, galat_d = jalankan([relatif])
        badan_v, hisab_v = normalisasi(keluar_v, dari_vm=True)
        badan_d, hisab_d = normalisasi(keluar_d)
        if persis:
            cek(f"{nama}: keluaran VM == langsung (persis)",
                kode_v == 0 and "GALAT VM" not in keluar_v
                and badan_v == badan_d and hisab_v == hisab_d,
                f"vm={badan_v!r}/{hisab_v!r} langsung={badan_d!r}/"
                f"{hisab_d!r} galat={galat_v!r}{galat_d!r}")
        else:
            cek(f"{nama}: keluaran VM == langsung kecuali redaksi galat",
                kode_v == 0 and "GALAT VM" not in keluar_v
                and badan_v[:2] == badan_d[:2]
                and badan_v[2].startswith("Tertangkap tawakkal: ")
                and "haram" in badan_v[2]
                and hisab_v == hisab_d,
                f"vm={badan_v!r} langsung={badan_d!r}")

    # Di luar subset: galat compiler menyebut penghalangnya persis.
    for nama, potongan in [
        ("kelas", "kelas belum didukung compiler subset"),
        ("medan", "atribut/medan .isi belum didukung"),
    ]:
        sumber = (
            "bismillah\n"
            f'niat: "uji penghalang {nama}"\n'
            "surah Uji:\n"
        )
        if nama == "kelas":
            sumber += (
                "    kelas Kotak:\n"
                "        medan isi\n"
                "    ayat utama:\n"
                "        ucap(\"tidak sampai sini\")\n"
                "        hisab.catat(\"uji\")\n"
            )
        else:
            sumber += (
                "    ayat utama:\n"
                "        kotak = {\"isi\": 1}\n"
                "        ucap(teks(kotak.isi))\n"
                "        hisab.catat(\"uji\")\n"
            )
        berkas = tmp / f"penghalang-{nama}.ones"
        berkas.write_text(sumber, encoding="utf-8")
        kode_c, bytecode, _ = jalankan(
            ["sistem/compiler.ones", berkas.relative_to(ROOT)])
        cek(f"penghalang {nama} ditolak dengan pesan persis",
            bytecode.startswith("GALAT KOMPILER: ")
            and potongan in bytecode,
            f"keluar={bytecode[:200]!r}")

print("== VM standalone menjalankan .tbc dari luar repo ==")
cek("theones-vm ada dan executable",
    VM_STANDALONE.is_file() and os.access(VM_STANDALONE, os.X_OK))
with tempfile.TemporaryDirectory(prefix="theones-vm-v05-") as tmp:
    tmp = Path(tmp)
    shutil.copy2(VM_STANDALONE, tmp / "theones-vm")
    for nama in ("sapa", "zakat", "evaluator-mini"):
        (tmp / f"{nama}.tbc").write_text(
            bytecode_tersimpan[nama], encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    for nama, potongan in [
        ("sapa", "Assalamualaikum, Miftah"),
        ("zakat", "Zakat mal: Rp2500000"),
        ("evaluator-mini", "Timbangan lurus: presedensi"),
    ]:
        hasil = subprocess.run(
            ["./theones-vm", f"{nama}.tbc"],
            capture_output=True, text=True, timeout=300,
            cwd=tmp, env=env)
        cek(f"standalone di temp dir menjalankan {nama}.tbc",
            hasil.returncode == 0 and potongan in hasil.stdout
            and "GALAT VM" not in hasil.stdout,
            f"kode={hasil.returncode} keluar={hasil.stdout!r} "
            f"galat={hasil.stderr!r}")

print(f"\n{lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
