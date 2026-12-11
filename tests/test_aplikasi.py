#!/usr/bin/env python3
"""Tes aplikasi THE ONES: keempat aplikasi berjalan + keluaran kunci.

Jalankan dari root repo:  python3 tests/test_aplikasi.py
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


print("== Aplikasi THE ONES ==")
harapan = {
    "laporan-harian.ones": [
        "LAPORAN HARIAN", "== Selesai ==", "== Sedang berjalan ==",
        "== Besok ==", "== Kendala ==", "=== HISAB ===",
        "tabayyun dulu"],
    "keuangan.ones": [
        "== Arus kas ==", "Saldo:", "== Amanah tabungan anak ==",
        "Kemajuan:", "1/4 dari target (pecahan eksak)",
        "== Zakat mal ==", "Nisab (85 gram emas):",
        "Belum mencapai nisab", "=== HISAB ==="],
    "jadwal-ibadah.ones": [
        "Jadwal ibadah", "Subuh", "Maghrib", "template",
        "Subhanallah x 33", "Alhamdulillah x 33",
        "Allahu Akbar x 33", "Total dzikir: 99 kali",
        "=== HISAB ==="],
    "audit.ones": [
        "Target: Minerva", "Payout (amanah, terkunci):",
        "Checklist: 6 dari 7 lolos",
        "Belum semua lolos", "1. P1 origin spoof",
        "Klaim belum terverifikasi", "=== HISAB ==="],
}
for nama_file, potongan in harapan.items():
    kode, keluar, galat = jalankan([ROOT / "aplikasi" / nama_file])
    cek(f"{nama_file} berjalan (exit 0)", kode == 0, galat.strip())
    for p in potongan:
        cek(f"{nama_file} memuat {p!r}", p in keluar)

# audit.ones menerima berkas data lain lewat argumen
kode, keluar, galat = jalankan(
    [ROOT / "aplikasi" / "audit.ones", "data-audit.txt"])
cek("audit.ones dengan argumen berkas data",
    kode == 0 and "Target: Minerva" in keluar,
    f"exit={kode} stderr={galat.strip()!r}")

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
