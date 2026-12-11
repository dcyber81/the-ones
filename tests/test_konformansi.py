#!/usr/bin/env python3
"""Suite konformansi THE ONES: satu korpus, semua jalur eksekusi.

Program yang sama dijalankan lewat setiap jalur yang mendukungnya:

  - bootstrap : python3 theones.py program.ones
  - selfhost  : python3 theones.py selfhost/theones.ones program.ones
  - vm        : sistem/vm-standalone/theones-vm program.ones
                (compiler subset -> bytecode -> VM, satu berkas)
  - ke-c      : sistem/ke-c/kompilasi.py --bangun, lalu biner native

Keluaran dinormalkan (banner niat VM, timestamp+hash hisab, entri
hisab milik VM sendiri dibuang) lalu di-diff terhadap jalur bootstrap
sebagai acuan. Divergensi semantik antarjalur = kegagalan tes yang
menyebut jalurnya. Kasus di luar subset suatu jalur dinyatakan
eksplisit di matriks `jalur` tiap kasus — bukan diam-diam dilewati;
lihat docs/konformansi.md untuk matriks subsetnya.

Jalankan dari root repo:  python3 tests/test_konformansi.py
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELFHOST = ROOT / "selfhost" / "theones.ones"
VM = ROOT / "sistem" / "vm-standalone" / "theones-vm"
KE_C = ROOT / "sistem" / "ke-c" / "kompilasi.py"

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


# ---------------------------------------------------------------- korpus
# jalur: subset jalur yang WAJIB mendukung kasus ini. Bootstrap selalu
# jadi acuan. VM/ke-c adalah subset terdokumentasi (docs/konformansi.md).

KORPUS = [
    ("contoh-sapa", ROOT / "examples" / "sapa.ones",
     {"bootstrap", "selfhost", "vm", "ke-c"}),
    ("contoh-refrain", ROOT / "examples" / "refrain.ones",
     {"bootstrap", "selfhost", "vm", "ke-c"}),
    ("contoh-waris-mini", ROOT / "sistem" / "contoh" / "waris-mini.ones",
     {"bootstrap", "selfhost", "vm", "ke-c"}),
    ("contoh-zakat", ROOT / "examples" / "zakat.ones",
     {"bootstrap", "selfhost"}),
    ("contoh-kamus", ROOT / "examples" / "kamus.ones",
     {"bootstrap", "selfhost"}),
]

KASUS = {
    "pecahan-eksak": ("""
bismillah
niat: "pecahan eksak sama di semua jalur"
surah Pecahan:
    ayat utama:
        ucap(teks(1 / 3 + 1 / 6))
        ucap(teks(120000000 * 1 / 8))
        ucap(teks(7 / 2))
        jika 1 / 3 + 1 / 6 == 1 / 2 maka:
            ucap("timbangan lurus")
        hisab.catat("pecahan selesai")
""", {"bootstrap", "selfhost", "vm", "ke-c"}),

    "amanah-beku": ("""
bismillah
niat: "amanah tidak berubah"
surah AmanahBeku:
    ayat utama:
        amanah titipan = 42
        tawakkal:
            titipan = 99
        jika_gagal galat:
            ucap("amanah menolak diubah")
        ucap(teks(titipan))
        hisab.catat("amanah utuh")
""", {"bootstrap", "selfhost"}),

    "amanah-alias": ("""
bismillah
niat: "alias amanah beku mendalam"
surah AmanahAlias:
    ayat utama:
        amanah daftar_titipan = [1, 2, 3]
        alias = daftar_titipan
        tawakkal:
            alias[0] = 99
        jika_gagal galat:
            ucap("alias menolak")
        ucap(teks(daftar_titipan[0]))
        hisab.catat("alias aman")
""", {"bootstrap", "selfhost"}),

    "gerbang-taint": ("""
bismillah
niat: "data haram tidak mengalir tanpa tabayyun"
surah Gerbang:
    ayat pemeriksa(x):
        kembali panjang(x) > 0
    ayat utama:
        kiriman = haram("kabar dari luar")
        tawakkal:
            ucap(kiriman)
        jika_gagal galat:
            ucap("haram ditahan")
        jika tabayyun(kiriman, pemeriksa) maka:
            bersih = taubat(kiriman, "teks")
            ucap(bersih)
        hisab.catat("gerbang bekerja")
""", {"bootstrap", "selfhost"}),

    "loop-jika": ("""
bismillah
niat: "loop dan percabangan"
surah LoopJika:
    ayat utama:
        total = 0
        ulangi i dalam [1, 2, 3, 4]:
            jika i % 2 == 0 maka:
                total = total + i
        ucap(teks(total))
        n = 0
        ulangi selama n < 3:
            n = n + 1
        ucap(teks(n))
        hisab.catat("loop selesai")
""", {"bootstrap", "selfhost", "vm"}),

    "closure": ("""
bismillah
niat: "closure menangkap variabel"
surah Closure:
    ayat pembuat_penambah(n):
        ayat tambah(x):
            kembali x + n
        kembali tambah
    ayat utama:
        tambah5 = pembuat_penambah(5)
        ucap(teks(tambah5(10)))
        hisab.catat("closure jalan")
""", {"bootstrap", "selfhost"}),
}


def normalisasi(keluar):
    """Samakan keluaran antarjalur: buang banner niat VM, timestamp
    dan hash hisab, serta entri hisab milik VM sendiri. Isi hisab
    program tetap dibandingkan."""
    baris = []
    for b in keluar.splitlines():
        if b.startswith("Niat program:") or b.startswith("Niat: "):
            continue
        b = re.sub(r" \[[^\]]*#[0-9a-f]{12}\]", "", b)
        b = re.sub(r" \[[^\]]*\]$", "", b) if "=== HISAB" not in b else b
        if "VM selesai tanpa galat" in b:
            continue
        baris.append(b.rstrip())
    # Penomoran hisab bisa bergeser bila VM menambah entri; samakan.
    hasil = []
    dalam_hisab = False
    nomor = 0
    for b in baris:
        if b.strip() == "=== HISAB ===":
            dalam_hisab = True
            hasil.append(b)
            continue
        if dalam_hisab:
            m = re.match(r"\s*\d+\.\s+(.*)", b)
            if m:
                nomor += 1
                hasil.append(f"{nomor}. {m.group(1)}")
                continue
        hasil.append(b)
    return "\n".join(hasil).strip()


def jalankan(perintah, cwd, timeout=180):
    env = dict(os.environ)
    env["THEONES_HISAB_LOG"] = str(
        Path(tempfile.gettempdir()) / "hisab-konformansi.log")
    try:
        h = subprocess.run([str(p) for p in perintah], capture_output=True,
                           text=True, timeout=timeout, cwd=cwd, env=env)
        return h.returncode, h.stdout, h.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "timeout"


def jalur_bootstrap(berkas, tmp):
    return jalankan([sys.executable, ROOT / "theones.py", berkas], tmp)


def jalur_selfhost(berkas, tmp):
    # Self-host membaca target lewat argumen (izin eksplisit pohonnya).
    return jalankan([sys.executable, ROOT / "theones.py", SELFHOST,
                     berkas], tmp, timeout=300)


def jalur_vm(berkas, tmp):
    return jalankan([VM, berkas], tmp)


def jalur_ke_c(berkas, tmp):
    biner = Path(tmp) / "program-native"
    kode, keluar, galat = jalankan(
        [sys.executable, KE_C, "--bangun", biner, berkas], tmp)
    if kode != 0:
        return kode, keluar, galat
    return jalankan([biner], tmp)


JALUR = {
    "bootstrap": jalur_bootstrap,
    "selfhost": jalur_selfhost,
    "vm": jalur_vm,
    "ke-c": jalur_ke_c,
}


def uji_kasus(nama, berkas, jalur_wajib, tmp):
    kode_acuan, keluar_acuan, galat_acuan = jalur_bootstrap(berkas, tmp)
    cek(f"{nama} [bootstrap acuan jalan]", kode_acuan == 0,
        f"exit={kode_acuan} stderr={galat_acuan.strip()[:200]!r}")
    if kode_acuan != 0:
        return
    acuan = normalisasi(keluar_acuan)
    for nama_jalur in ("selfhost", "vm", "ke-c"):
        if nama_jalur not in jalur_wajib:
            continue
        if nama_jalur == "ke-c" and not shutil.which("cc"):
            print(f"  LEWAT  {nama} [ke-c] cc tidak ada")
            continue
        kode, keluar, galat = JALUR[nama_jalur](berkas, tmp)
        sama = kode == 0 and normalisasi(keluar) == acuan
        detail = ""
        if not sama:
            detail = (f"exit={kode} stderr={galat.strip()[:200]!r}\n"
                      f"    acuan : {acuan!r}\n"
                      f"    {nama_jalur}: {normalisasi(keluar)!r}")
        cek(f"{nama} [{nama_jalur} == bootstrap]", sama, detail)


print("== Konformansi antarjalur eksekusi ==")
# Self-host membaca target lewat baca_berkas tersandbox: jalur target
# harus relatif terhadap root repo (pohon yang diizinkan argumen).
# Contoh dijalankan di tempatnya (impor ../pustaka tetap bekerja,
# hisab dialihkan lewat THEONES_HISAB_LOG); kasus buatan ditulis ke
# folder sementara di dalam repo lalu dibersihkan.
tmp_kasus = ROOT / "tests" / ".konformansi-tmp"
tmp_kasus.mkdir(exist_ok=True)
try:
    for nama, berkas, jalur in KORPUS:
        uji_kasus(nama, berkas.relative_to(ROOT), jalur, ROOT)
    for nama, (sumber, jalur) in KASUS.items():
        berkas = tmp_kasus / f"{nama}.ones"
        berkas.write_text(sumber.lstrip("\n"), encoding="utf-8")
        uji_kasus(nama, berkas.relative_to(ROOT), jalur, ROOT)
finally:
    shutil.rmtree(tmp_kasus, ignore_errors=True)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
