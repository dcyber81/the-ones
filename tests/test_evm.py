#!/usr/bin/env python3
"""Tes compiler THE ONES -> EVM: vault-mini.ones menjadi bytecode
langsung (tanpa Solidity), di-deploy ke anvil lokal, skenario
setor/karantina/tarik + penolakan dijalankan lewat cast.

Jalankan dari root repo:  python3 tests/test_evm.py
Butuh Foundry (anvil+cast) di ~/workspace/tools/foundry/bin atau PATH.
Semua lokal: tidak ada rantai publik yang disentuh.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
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


def cari_alat(nama):
    jalur = shutil.which(nama)
    if jalur:
        return jalur
    kandidat = Path.home() / "workspace" / "tools" / "foundry" / "bin" / nama
    return str(kandidat) if kandidat.exists() else None


print("== Kompilasi vault-mini.ones -> bytecode EVM ==")
hasil = subprocess.run(
    [sys.executable, str(INTERPRETER),
     str(ROOT / "kripto" / "evm" / "compiler-evm.ones"),
     "kripto/vault-mini.ones"],
    capture_output=True, text=True, timeout=180, cwd=ROOT)
bytecode = hasil.stdout.strip()
cek("compiler berjalan (exit 0)", hasil.returncode == 0, hasil.stderr.strip())
cek("keluaran satu baris hex 0x...", bytecode.startswith("0x")
    and all(c in "0123456789abcdef" for c in bytecode[2:]), bytecode[:80])
ukuran_total = (len(bytecode) - 2) // 2
cek("ukuran bytecode masuk akal (< 2 KB)", 100 < ukuran_total < 2048,
    f"{ukuran_total} byte")
# Selector = 4 byte pertama keccak256(tandatangan), dihitung compiler
# sendiri dalam THE ONES; nilai acuan dari perhitungan independen.
for selector in ["89efdb4d", "029acbc0", "84d9bc38", "557affc0", "707f6fbc"]:
    cek(f"selector {selector} ada di bytecode", selector in bytecode)
for topic in ["22c18fe8", "a05d5a9a", "ddb18ed4"]:
    cek(f"topic hisab {topic} ada di bytecode", topic in bytecode)

# Program kontrak tanpa bismillah ditolak compiler sebelum bytecode lahir.
sementara = ROOT / "tests" / "tmp-tanpa-bismillah.ones"
sementara.write_text('niat: "tanpa bismillah"\nsurah X:\n    amanah s: peta\n')
try:
    hasil = subprocess.run(
        [sys.executable, str(INTERPRETER),
         str(ROOT / "kripto" / "evm" / "compiler-evm.ones"),
         "tests/tmp-tanpa-bismillah.ones"],
        capture_output=True, text=True, timeout=60, cwd=ROOT)
    cek("program tanpa bismillah ditolak compiler",
        "GALAT KOMPILER" in hasil.stdout and "bismillah" in hasil.stdout,
        hasil.stdout.strip())
finally:
    sementara.unlink(missing_ok=True)

anvil = cari_alat("anvil")
cast = cari_alat("cast")
if not anvil or not cast:
    print("  LEWAT  anvil/cast tidak ditemukan; uji rantai lokal dilewati")
    print(f"\nHasil: {lolos} lolos, {gagal} gagal")
    sys.exit(1 if gagal else 0)

# port bebas untuk anvil lokal
soket = socket.socket()
soket.bind(("127.0.0.1", 0))
port = soket.getsockname()[1]
soket.close()
rpc = f"http://127.0.0.1:{port}"

K0 = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
K1 = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"
A0 = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
A1 = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"
ETH = 10 ** 18


def cast_jalankan(args):
    # --rpc-url harus sebelum argumen posisional (send --create menelan
    # semua argumen sesudah CODE sebagai ARGS).
    return subprocess.run([cast, args[0], "--rpc-url", rpc] + args[1:],
                          capture_output=True, text=True, timeout=60)


def kirim(kunci, tujuan, *args, nilai=None):
    perintah = ["send", "--private-key", kunci, tujuan, *args, "--json"]
    if nilai:
        perintah += ["--value", nilai]
    hasil = cast_jalankan(perintah)
    if hasil.returncode != 0:
        return None
    return json.loads(hasil.stdout)


def panggil(dari, tujuan, tandatangan):
    hasil = cast_jalankan(["call", "--from", dari, tujuan, tandatangan])
    return int(hasil.stdout.strip().split()[0]) if hasil.returncode == 0 else None


proses_anvil = subprocess.Popen(
    [anvil, "--port", str(port), "--silent"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        if cast_jalankan(["block-number"]).returncode == 0:
            break
        time.sleep(0.2)

    print("== Deploy + skenario di anvil lokal ==")
    deploy = kirim(K0, "--create", bytecode)
    cek("deploy bytecode berhasil", deploy is not None
        and deploy["status"] == "0x1")
    alamat = deploy["contractAddress"]
    kode = cast_jalankan(["code", alamat]).stdout.strip()
    cek("runtime terpasang 477 byte", (len(kode) - 2) // 2 == 477,
        f"{(len(kode) - 2) // 2} byte")

    tx = kirim(K0, alamat, "setor_bersih()", nilai="1ether")
    cek("setor_bersih 1 ETH berhasil + hisab tercatat",
        tx is not None and tx["status"] == "0x1" and len(tx["logs"]) == 1
        and tx["logs"][0]["topics"][0].startswith("0x22c18fe8"))
    cek("saldo_saya A0 = 1 ETH",
        panggil(A0, alamat, "saldo_saya()(uint256)") == ETH)

    tx = kirim(K1, alamat, "setor_asing(address)", A0, nilai="0.5ether")
    cek("setor_asing 0.5 ETH masuk karantina + hisab 3 topic",
        tx is not None and tx["status"] == "0x1"
        and len(tx["logs"][0]["topics"]) == 3)
    cek("karantina_saya A0 = 0.5 ETH",
        panggil(A0, alamat, "karantina_saya()(uint256)") == ETH // 2)
    cek("saldo bersih A0 tidak tercampur karantina",
        panggil(A0, alamat, "saldo_saya()(uint256)") == ETH)
    cek("saldo_saya A1 = 0 (isolasi amanah)",
        panggil(A1, alamat, "saldo_saya()(uint256)") == 0)

    tx = kirim(K0, alamat, "tarik(uint256)", str(ETH * 2 // 5))
    cek("tarik 0.4 ETH oleh pemilik berhasil",
        tx is not None and tx["status"] == "0x1")
    cek("saldo_saya A0 = 0.6 ETH sesudah tarik",
        panggil(A0, alamat, "saldo_saya()(uint256)") == ETH * 3 // 5)

    print("== Penolakan (revert) ==")
    penolakan = [
        ("A1 tarik (saldo 0, karantina orang lain tak tersentuh)",
         lambda: kirim(K1, alamat, "tarik(uint256)", "1")),
        ("tarik melebihi saldo", lambda: kirim(K0, alamat, "tarik(uint256)", str(2 * ETH))),
        ("tarik nol", lambda: kirim(K0, alamat, "tarik(uint256)", "0")),
        ("setor_bersih tanpa nilai", lambda: kirim(K0, alamat, "setor_bersih()")),
        ("ETH polos tanpa catatan hisab",
         lambda: None if cast_jalankan(
             ["send", "--private-key", K0, alamat,
              "--value", "0.1ether"]).returncode != 0 else "lolos"),
        ("selector asing", lambda: kirim(K0, alamat, "0xdeadbeef")),
        ("tarik sambil melampirkan ETH",
         lambda: kirim(K0, alamat, "tarik(uint256)", "1", nilai="0.1ether")),
    ]
    for nama, aksi in penolakan:
        cek(f"ditolak: {nama}", aksi() is None)

    saldo_kontrak = int(cast_jalankan(["balance", alamat]).stdout.strip())
    cek("saldo kontrak akhir = 1.1 ETH (0.6 bersih + 0.5 karantina)",
        saldo_kontrak == ETH * 11 // 10, str(saldo_kontrak))
finally:
    proses_anvil.terminate()
    try:
        proses_anvil.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proses_anvil.kill()

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
