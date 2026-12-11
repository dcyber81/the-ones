#!/usr/bin/env python3
"""Tes VM standalone: theones-vm sendirian di direktori sementara.

Menyalin HANYA sistem/vm-standalone/theones-vm (plus berkas masukan
contoh) ke temp dir di luar repo, lalu menjalankannya langsung lewat
shebang dari direktori itu: .ones dikompilasi+dijalankan, .tbc
dijalankan, bytecode haram ditolak dengan kode keluar bukan-nol, dan
--kompilasi menghasilkan .tbc yang bisa dijalankan. Terakhir membangun
ulang lewat bangun.py dua kali dan memastikan hasilnya identik.

Jalankan dari root repo:  python3 tests/test_vm_standalone.py
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VM_STANDALONE = ROOT / "sistem" / "vm-standalone" / "theones-vm"
BANGUN = ROOT / "sistem" / "vm-standalone" / "bangun.py"
CONTOH = ROOT / "sistem" / "contoh"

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


def jalankan_vm(cwd, args):
    # Tanpa PYTHONPATH: membuktikan tidak ada impor dari repo.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    hasil = subprocess.run(
        ["./theones-vm"] + [str(a) for a in args],
        capture_output=True, text=True, timeout=120, cwd=cwd, env=env)
    return hasil.returncode, hasil.stdout, hasil.stderr


print("== VM standalone (satu berkas, tanpa repo) ==")
cek("theones-vm ada dan executable",
    VM_STANDALONE.is_file() and os.access(VM_STANDALONE, os.X_OK))

with tempfile.TemporaryDirectory(prefix="theones-vm-tes-") as tmp:
    tmp = Path(tmp)
    shutil.copy2(VM_STANDALONE, tmp / "theones-vm")
    for nama in ("waris-mini.ones", "panggil.tbc", "haram-ditolak.tbc"):
        shutil.copy2(CONTOH / nama, tmp / nama)
    cek("temp dir hanya berisi theones-vm + masukan contoh",
        sorted(p.name for p in tmp.iterdir()) == [
            "haram-ditolak.tbc", "panggil.tbc", "theones-vm",
            "waris-mini.ones"])

    kode, keluar, galat = jalankan_vm(tmp, ["waris-mini.ones"])
    cek(".ones dikompilasi lalu dijalankan VM",
        kode == 0
        and "Niat program: membagi waris mini di mesin virtual" in keluar
        and "Istri (1/8): Rp15000000" in keluar
        and "Ibu (1/6): Rp20000000" in keluar
        and "Anak laki-laki (sisa): Rp85000000" in keluar
        and "Timbangan lurus" in keluar
        and "=== HISAB ===" in keluar,
        f"kode={kode} keluar={keluar!r} galat={galat!r}")

    kode, keluar, galat = jalankan_vm(tmp, ["panggil.tbc"])
    cek(".tbc dijalankan langsung (subrutin CALL/RET)",
        kode == 0 and "\n15000000\n" in keluar
        and "bagian istri terhitung di VM" in keluar,
        f"kode={kode} keluar={keluar!r} galat={galat!r}")

    kode, keluar, galat = jalankan_vm(tmp, ["haram-ditolak.tbc"])
    cek("bytecode haram ditolak VM, kode keluar bukan-nol",
        kode != 0
        and "GALAT VM: data haram ditolak UCAP" in keluar
        and "tidak boleh sampai sini" not in keluar,
        f"kode={kode} keluar={keluar!r} galat={galat!r}")

    kode, keluar, galat = jalankan_vm(
        tmp, ["--kompilasi", "waris-mini.ones", "-o", "hasil.tbc"])
    hasil_tbc = tmp / "hasil.tbc"
    baris = (hasil_tbc.read_text(encoding="utf-8").splitlines()
             if hasil_tbc.is_file() else [])
    cek("--kompilasi menulis bytecode BISMILLAH + NIAT",
        kode == 0 and len(baris) >= 2 and baris[0] == "BISMILLAH"
        and baris[1].startswith("NIAT") and baris[-1] == "HALT",
        f"kode={kode} baris={baris[:3]!r} galat={galat!r}")

    kode, keluar, galat = jalankan_vm(tmp, ["hasil.tbc"])
    cek("bytecode hasil --kompilasi bisa dijalankan",
        kode == 0 and "Istri (1/8): Rp15000000" in keluar,
        f"kode={kode} keluar={keluar!r} galat={galat!r}")

    kode, keluar, galat = jalankan_vm(tmp, ["tidak-ada.ones"])
    cek("berkas hilang -> kode keluar 1", kode == 1,
        f"kode={kode} galat={galat!r}")

# Bangun ulang: dua kali berturut-turut harus identik byte-per-byte,
# dan --cek harus menyatakan mutakhir sesudahnya.
def bangun(args):
    hasil = subprocess.run(
        [sys.executable, str(BANGUN)] + args,
        capture_output=True, text=True, timeout=60, cwd=ROOT)
    return hasil.returncode, hasil.stdout, hasil.stderr


def sha256_berkas(jalur):
    return hashlib.sha256(jalur.read_bytes()).hexdigest()


kode1, _, galat1 = bangun([])
hash1 = sha256_berkas(VM_STANDALONE)
kode2, _, galat2 = bangun([])
hash2 = sha256_berkas(VM_STANDALONE)
cek("bangun ulang idempoten (identik byte-per-byte)",
    kode1 == 0 and kode2 == 0 and hash1 == hash2,
    f"kode={kode1}/{kode2} hash={hash1} vs {hash2} galat={galat1}{galat2}")
kode, keluar, galat = bangun(["--cek"])
cek("bangun.py --cek menyatakan theones-vm mutakhir", kode == 0,
    f"kode={kode} keluar={keluar!r} galat={galat!r}")
cek("theones-vm tetap executable sesudah bangun ulang",
    os.access(VM_STANDALONE, os.X_OK))

print(f"\n{lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
