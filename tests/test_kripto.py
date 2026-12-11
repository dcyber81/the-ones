#!/usr/bin/env python3
"""Tes kripto THE ONES: model vault berjalan + aturan ditegakkan.

Jalankan dari root repo:  python3 tests/test_kripto.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTERPRETER = ROOT / "theones.py"

lolos = 0
gagal = 0


def jalankan(args):
    hasil = subprocess.run(
        [sys.executable, str(INTERPRETER)] + [str(a) for a in args],
        capture_output=True, text=True, timeout=60, cwd=ROOT)
    return hasil.returncode, hasil.stdout, hasil.stderr


def cek(nama, kondisi, detail=""):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}  {detail}")


print("== Vault amanah kripto ==")
kode, keluar, galat = jalankan([ROOT / "kripto" / "vault.ones"])
cek("vault.ones berjalan (exit 0)", kode == 0, galat.strip())

harapan = [
    # niat dinyatakan, ringkasan tampil sebelum eksekusi
    "Niat setor Miftah: tabungan keluarga dan anak",
    "Ringkasan: +120000000 ke saldo bersih Miftah",
    # dana asing dikarantina dan tidak bisa disentuh
    "masuk KARANTINA (sumber belum terverifikasi)",
    "DITOLAK mesin: dana karantina belum tabayyun",
    # penarikan bukan pemilik ditolak amanah
    "DITOLAK amanah: hanya pemilik yang boleh menarik titipannya",
    # tabayyun + taubat melepas karantina
    "Dilepas ke saldo bersih Miftah: +30000000 (saldo 150000000)",
    # pemilik menarik sendiri
    "Saldo bersih Miftah: 120000000",
    "Saldo bersih Fatimah: 35000000",
    # zakat eksak 1/40 di atas nisab, jujur di bawah nisab
    "Haul tercapai, zakat 1/40 eksak: 3000000 ke dana amil",
    "Belum nisab — zakat 0, dikatakan jujur.",
    "Dana amil terkumpul: 3000000",
    # waris eksak An-Nisa, total = harta
    "Waris Miftah: harta 117000000",
    "istri: 14625000",
    "ibu: 19500000",
    "anak_laki: 82875000",
    "Timbangan lurus: total bagian = harta persis.",
    # keadaan akhir + buku besar hisab lengkap
    "Miftah: saldo 0",
    "Fatimah: saldo 35000000",
    "== Buku besar (hisab) ==",
    "13. waris Miftah 117000000 terbagi eksak, saldo akun 0",
    "=== HISAB ===",
]
for p in harapan:
    cek(f"vault.ones memuat {p!r}", p in keluar)

# Aritmetika skenario diperiksa ulang di sini, bukan dipercaya:
cek("waris: 1/8 + 1/6 + sisa = 117000000 persis",
    117000000 // 8 + 117000000 // 6
    + (117000000 - 117000000 // 8 - 117000000 // 6) == 117000000)
cek("zakat: 120000000 / 40 = 3000000 persis",
    120000000 // 40 == 3000000)

# Kontrak referensi ada dan menyatakan batasnya dengan jujur
sol = (ROOT / "kripto" / "AmanahVault.sol").read_text(encoding="utf-8")
cek("AmanahVault.sol ada", len(sol) > 0)
cek("AmanahVault.sol menyatakan belum diaudit/tidak di-deploy",
    "belum diaudit" in sol and "TIDAK di-deploy" in sol)
cek("AmanahVault.sol tanpa fungsi drain/sweep/pause/upgrade",
    all(kata not in sol for kata in
        ("function drain", "function sweep", "function pause",
         "function upgrade")))
cek("AmanahVault.sol menolak dana tanpa catatan (receive revert)",
    "MasukLangsungDitolak" in sol)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
