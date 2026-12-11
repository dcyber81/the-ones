#!/usr/bin/env python3
"""Tes compiler THE ONES -> EVM: vault-mini.ones menjadi bytecode
langsung (tanpa Solidity), di-deploy ke anvil lokal, skenario
setor/karantina/lepas-karantina-dengan-hash-bukti/rotasi-amil/tarik
+ penolakan dijalankan lewat cast. Amil awal = pen-deploy (disimpan
init code ke slot storage); tes men-deploy dari akun ketiga supaya
amil terpisah dari pemilik saldo dan penyetor asing, lalu merotasi
amil ke akun keempat dan membuktikan amil lama kehilangan kuasa
lepas sedangkan amil baru bisa melepas dengan hash bukti.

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
for selector in ["89efdb4d", "029acbc0", "a8a7a881", "0bddc2f9",
                 "84d9bc38", "557affc0", "707f6fbc", "f7949e75"]:
    cek(f"selector {selector} ada di bytecode", selector in bytecode)
for topic in ["22c18fe8", "a05d5a9a", "ddb18ed4", "a933846a", "c10db3f9"]:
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
K2 = "0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a"
K3 = "0x7c852118294e51e653712a81e05800f419141751be58f605c371e15141b007a6"
A0 = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
A1 = "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"
A2 = "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"  # pen-deploy = amil awal
A3 = "0x90F79bf6EB2c4f870365E785982E1f101E93b906"  # amil baru sesudah rotasi
ETH = 10 ** 18
# Hash bukti tabayyun contoh: keccak256 dokumen bukti di luar rantai.
# Di rantai hash ini hanya dicatat di hisab, tidak diverifikasi.
HASH_BUKTI = ("0xaef50bc041c72ba38c76e9eef9ae522b72756f9b0b3516a10de6"
              "fb418b7fdfab")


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
    # Deploy dari A2: amil awal = pen-deploy, terpisah dari
    # pemilik (A0) dan penyetor asing (A1).
    deploy = kirim(K2, "--create", bytecode)
    cek("deploy bytecode berhasil", deploy is not None
        and deploy["status"] == "0x1")
    alamat = deploy["contractAddress"]
    kode = cast_jalankan(["code", alamat]).stdout.strip()
    cek("runtime terpasang 1034 byte", (len(kode) - 2) // 2 == 1034,
        f"{(len(kode) - 2) // 2} byte")
    hasil_amil = cast_jalankan(
        ["call", "--from", A0, alamat, "amil_saya()(address)"])
    cek("amil_saya = pen-deploy A2",
        hasil_amil.returncode == 0
        and hasil_amil.stdout.strip().lower() == A2.lower(),
        hasil_amil.stdout.strip())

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
    cek("saldo kontrak = 1.1 ETH (0.6 bersih + 0.5 karantina)",
        saldo_kontrak == ETH * 11 // 10, str(saldo_kontrak))

    print("== Pelepasan karantina: hash bukti + hanya amil ==")
    lepas = "lepas_karantina(address,uint256)"
    cek("ditolak: amil melepas dengan hash bukti nol",
        kirim(K2, alamat, lepas, A0, "0") is None)
    cek("ditolak: penyetor asing (A1) melepas karantina",
        kirim(K1, alamat, lepas, A0, HASH_BUKTI) is None)
    cek("ditolak: pemilik (A0, bukan amil) melepas karantinanya sendiri",
        kirim(K0, alamat, lepas, A0, HASH_BUKTI) is None)
    cek("ditolak: amil melepas karantina kosong (A1)",
        kirim(K2, alamat, lepas, A1, HASH_BUKTI) is None)
    cek("ditolak: lepas_karantina sambil melampirkan ETH",
        kirim(K2, alamat, lepas, A0, HASH_BUKTI, nilai="0.1ether") is None)
    cek("karantina A0 utuh sesudah penolakan pelepasan",
        panggil(A0, alamat, "karantina_saya()(uint256)") == ETH // 2)

    print("== Rotasi amil (syura/amanah) ==")
    cek("ditolak: bukan amil (A0) merotasi amil",
        kirim(K0, alamat, "ganti_amil(address)", A3) is None)
    cek("ditolak: bukan amil (A1) merotasi amil ke dirinya",
        kirim(K1, alamat, "ganti_amil(address)", A1) is None)
    cek("ditolak: amil merotasi ke alamat nol",
        kirim(K2, alamat, "ganti_amil(address)",
              "0x0000000000000000000000000000000000000000") is None)
    cek("ditolak: ganti_amil sambil melampirkan ETH",
        kirim(K2, alamat, "ganti_amil(address)", A3, nilai="0.1ether") is None)
    hasil_amil = cast_jalankan(
        ["call", "--from", A0, alamat, "amil_saya()(address)"])
    cek("amil masih A2 sesudah penolakan rotasi",
        hasil_amil.returncode == 0
        and hasil_amil.stdout.strip().lower() == A2.lower(),
        hasil_amil.stdout.strip())

    tx = kirim(K2, alamat, "ganti_amil(address)", A3)
    log = tx["logs"][0] if tx and tx["logs"] else {}
    cek("amil merotasi ke A3 + hisab AmilDiganti 3 topic",
        tx is not None and tx["status"] == "0x1"
        and len(tx["logs"]) == 1 and len(log.get("topics", [])) == 3
        and log["topics"][0].startswith("0xc10db3f9"))
    cek("hisab rotasi: terindeks amil lama A2 + amil baru A3, tanpa data",
        log["topics"][1].lower().endswith(A2[2:].lower())
        and log["topics"][2].lower().endswith(A3[2:].lower())
        and log["data"] == "0x")
    hasil_amil = cast_jalankan(
        ["call", "--from", A0, alamat, "amil_saya()(address)"])
    cek("amil_saya = A3 sesudah rotasi",
        hasil_amil.returncode == 0
        and hasil_amil.stdout.strip().lower() == A3.lower(),
        hasil_amil.stdout.strip())
    cek("ditolak: amil lama (A2) melepas karantina sesudah rotasi",
        kirim(K2, alamat, lepas, A0, HASH_BUKTI) is None)
    cek("ditolak: amil lama (A2) merotasi balik",
        kirim(K2, alamat, "ganti_amil(address)", A2) is None)
    cek("karantina A0 utuh sesudah rotasi",
        panggil(A0, alamat, "karantina_saya()(uint256)") == ETH // 2)

    tx = kirim(K3, alamat, lepas, A0, HASH_BUKTI)
    log = tx["logs"][0] if tx and tx["logs"] else {}
    cek("amil baru melepas karantina A0 + hisab KarantinaDilepas 3 topic",
        tx is not None and tx["status"] == "0x1"
        and len(tx["logs"]) == 1 and len(log.get("topics", [])) == 3
        and log["topics"][0].startswith("0xa933846a"))
    cek("hisab pelepasan: terindeks amil A3 + pemilik A0, "
        "data 0.5 ETH + hash bukti",
        log["topics"][1].lower().endswith(A3[2:].lower())
        and log["topics"][2].lower().endswith(A0[2:].lower())
        and int(log["data"][2:66], 16) == ETH // 2
        and int(log["data"][66:], 16) == int(HASH_BUKTI, 16))
    cek("karantina A0 = 0 sesudah dilepas",
        panggil(A0, alamat, "karantina_saya()(uint256)") == 0)
    cek("saldo bersih A0 = 1.1 ETH (0.6 + 0.5 dilepas)",
        panggil(A0, alamat, "saldo_saya()(uint256)") == ETH * 11 // 10)
    cek("ditolak: amil baru melepas lagi karantina yang sudah kosong",
        kirim(K3, alamat, lepas, A0, HASH_BUKTI) is None)
    saldo_kontrak = int(cast_jalankan(["balance", alamat]).stdout.strip())
    cek("saldo kontrak tetap 1.1 ETH (pelepasan hanya pindah catatan)",
        saldo_kontrak == ETH * 11 // 10, str(saldo_kontrak))

    tx = kirim(K0, alamat, "tarik(uint256)", str(ETH * 11 // 10))
    cek("pemilik menarik penuh 1.1 ETH sesudah pelepasan",
        tx is not None and tx["status"] == "0x1")
    cek("saldo bersih A0 = 0 sesudah tarik penuh",
        panggil(A0, alamat, "saldo_saya()(uint256)") == 0)
    saldo_kontrak = int(cast_jalankan(["balance", alamat]).stdout.strip())
    cek("saldo kontrak akhir = 0", saldo_kontrak == 0, str(saldo_kontrak))
finally:
    proses_anvil.terminate()
    try:
        proses_anvil.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proses_anvil.kill()

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
