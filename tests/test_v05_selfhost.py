#!/usr/bin/env python3
"""Tes v0.5 lane B: closure capture di interpreter self-host.

Paritas bootstrap (theones.py) vs self-host
(python3 theones.py selfhost/theones.ones program.ones) untuk
semantik closure bootstrap yang sebenarnya:

- tangkapan HIDUP, bukan salinan saat definisi: perubahan variabel
  sesudah ayat didefinisikan terlihat saat dipanggil (termasuk
  ayat saudara yang didefinisikan belakangan dan variabel loop);
- penetapan nama biasa di dalam ayat membayangi tangkapan (counter
  skalar tidak persisten: 1, 1), tetapi mutasi indeks wadah
  tangkapan persisten (counter kotak: 1, 2) dan terlihat lewat
  closure saudara maupun bingkai definisi;
- tangkapan amanah: bisa dibaca (pemeriksa tabayyun), penetapan
  dan mutasi indeksnya ditolak, parameter boleh membayanginya;
- ayat sebagai nilai: dikembalikan, diteruskan sebagai argumen,
  disimpan di daftar, dipanggil langsung dari hasil panggilan.

Jalankan dari root repo:  python3 tests/test_v05_selfhost.py
Subprocess saja, ber-seed, tanpa jaringan. Program uji ditulis ke
folder sementara di bawah tests/ supaya jalur relatifnya bisa
dibaca interpreter self-host dari folder selfhost/.
"""

import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTERPRETER = ROOT / "theones.py"
SELFHOST = ROOT / "selfhost" / "theones.ones"

# Ber-seed: faktor pengali dan batas pemeriksa tetap antar-jalan,
# tetapi tidak ditulis tangan di program uji.
rng = random.Random(20261211)
FAKTOR = rng.randint(3, 9)
BATAS = rng.randint(20, 90)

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


def normalisasi(keluar):
    """Baris hisab bootstrap membawa timestamp+hash; self-host tidak."""
    return re.sub(r" \[[^\]]*#[0-9a-f]{12}\]", "", keluar)


def jalankan(args, env, timeout=120):
    hasil = subprocess.run(
        [sys.executable, str(INTERPRETER)] + [str(a) for a in args],
        capture_output=True, text=True, timeout=timeout,
        cwd=ROOT, env=env)
    return hasil.returncode, hasil.stdout, hasil.stderr


PROGRAM_PABRIK = f"""bismillah
niat: "uji closure pabrik counter"
surah Uji:
    ayat buat_pengali(faktor):
        ayat kali(x):
            kembali x * faktor
        kembali kali
    ayat buat_counter_skalar():
        hitung = 0
        ayat naik():
            hitung = hitung + 1
            kembali hitung
        kembali naik
    ayat buat_counter_kotak():
        kotak = [0]
        ayat naik():
            kotak[0] = kotak[0] + 1
            kembali kotak[0]
        kembali naik
    ayat buat_pasangan():
        kotak = [0]
        ayat naik():
            kotak[0] = kotak[0] + 1
            kembali kotak[0]
        ayat lihat():
            kembali kotak[0]
        kembali [naik, lihat]
    ayat hidup():
        x = 1
        ayat ambil():
            kembali x
        x = 2
        kembali ambil
    ayat bersarang(a):
        ayat tengah(b):
            ayat dalam(c):
                kembali a + b + c
            kembali dalam
        kembali tengah
    ayat saudara():
        ayat a():
            kembali b() + 1
        ayat b():
            kembali 7
        kembali a()
    ayat rekursi():
        dasar = 3
        ayat hitung(n):
            jika n == 0 maka:
                kembali dasar
            kembali hitung(n - 1) + 1
        kembali hitung(2)
    ayat utama:
        kali_f = buat_pengali({FAKTOR})
        kali3 = buat_pengali(3)
        ucap(kali_f(4) + kali3(4))
        c = buat_counter_skalar()
        ucap(c())
        ucap(c())
        k = buat_counter_kotak()
        ucap(k())
        ucap(k())
        k2 = buat_counter_kotak()
        ucap(k2())
        p = buat_pasangan()
        naik = p[0]
        lihat = p[1]
        ucap(naik())
        ucap(lihat())
        ucap(naik())
        ucap(lihat())
        ucap(hidup()())
        hasil = []
        ulangi i dalam [1, 2, 3]:
            ayat ambil():
                kembali i
            hasil = tambah(hasil, ambil)
        ucap(hasil[0]())
        ucap(hasil[2]())
        ucap(bersarang(100)(20)(3))
        ucap(saudara())
        ucap(rekursi())
"""

HARAPAN_PABRIK = "\n".join(str(x) for x in [
    FAKTOR * 4 + 12,   # dua pabrik pengali mandiri
    1, 1,              # counter skalar: penetapan membayangi, tak persisten
    1, 2, 1,           # counter kotak persisten; pabrik kedua mandiri
    1, 1, 2, 2,        # pasangan naik/lihat berbagi tangkapan yang sama
    2,                 # tangkapan hidup: x diubah sesudah definisi
    3, 3,              # closure loop berbagi bingkai: nilai i terakhir
    123,               # tangkapan bersarang tiga tingkat
    8,                 # ayat saudara didefinisikan belakangan terlihat
    5,                 # rekursi ayat bersarang + tangkapan dasar
]) + "\n"

PROGRAM_PEMERIKSA = f"""bismillah
niat: "uji closure pemeriksa amanah"
surah Uji:
    ayat buat_pemeriksa(batas):
        amanah batas_amanah = batas
        ayat cek(x):
            kembali x <= batas_amanah
        kembali cek
    ayat langgar():
        amanah batas = 10
        ayat rusak():
            batas = 99
            kembali batas
        ayat baca():
            kembali batas
        tawakkal:
            ucap(rusak())
        jika_gagal pesan:
            ucap("penetapan amanah tangkapan ditolak")
        kembali baca()
    ayat bayangan():
        amanah nilai = 5
        ayat pakai(nilai):
            nilai = nilai + 1
            kembali nilai
        ucap(pakai(10))
        kembali nilai
    ayat amanah_bayangan():
        x = 1
        ayat dalam():
            amanah x = 2
            kembali x
        ucap(dalam())
        kembali x
    ayat kotak_amanah():
        amanah kotak = [1]
        ayat rusak():
            kotak[0] = 9
            kembali kotak[0]
        tawakkal:
            ucap(rusak())
        jika_gagal pesan:
            ucap("mutasi amanah tangkapan ditolak")
        kembali kotak[0]
    ayat utama:
        cek = buat_pemeriksa({BATAS})
        data_baik = haram({BATAS - 8})
        ucap(tabayyun(data_baik, cek))
        ucap(taubat(data_baik))
        data_buruk = haram({BATAS + 100})
        ucap(tabayyun(data_buruk, cek))
        ucap(langgar())
        ucap(bayangan())
        ucap(amanah_bayangan())
        ucap(kotak_amanah())
"""

HARAPAN_PEMERIKSA = "\n".join([
    "benar", str(BATAS - 8),   # pemeriksa menangkap batas amanah
    "salah",                   # di atas batas: tabayyun menolak
    "penetapan amanah tangkapan ditolak", "10",
    "11", "5",                 # parameter membayangi amanah tangkapan
    "2", "1",                  # amanah baru membayangi tangkapan biasa
    "mutasi amanah tangkapan ditolak", "1",
]) + "\n"

PROGRAM_NILAI = """bismillah
niat: "uji ayat sebagai nilai"
surah Uji:
    ambang = 10
    ayat baca_ambang():
        kembali ambang
    ambang = 20
    ayat terapkan(f, x):
        kembali f(x)
    ayat buat(faktor):
        ayat kali(x):
            kembali x * faktor
        kembali kali
    ayat utama:
        ucap(baca_ambang())
        ambang = 99
        ucap(baca_ambang())
        ucap(terapkan(buat(6), 7))
        daftar = [buat(3)]
        ucap(daftar[0](5))
        ucap(buat(10)(4))
        ucap(buat(2))
        jika benar maka:
            y = 9
            ayat ambil_y():
                kembali y
            ucap(ambil_y())
"""

HARAPAN_NILAI = "20\n20\n42\n15\n40\n<ayat kali>\n9\n"

PROGRAM_BERSARANG_MUTASI = """bismillah
niat: "uji mutasi tangkapan bersarang"
surah Uji:
    ayat bersarang_mutasi():
        kotak = [0]
        ayat tengah():
            ayat dalam():
                kotak[0] = kotak[0] + 1
                kembali kotak[0]
            ayat lihat():
                kembali kotak[0]
            ucap(dalam())
            ucap(lihat())
            kembali lihat
        lihat_luar = tengah()
        ucap(lihat_luar())
        kembali kotak[0]
    ayat ganti_saudara():
        ayat a():
            kembali b()
        ayat b():
            kembali 1
        ayat b2():
            kembali 2
        b = b2
        kembali a()
    ayat kamus_counter():
        keadaan = {"n": 0}
        ayat naik():
            keadaan["n"] = keadaan["n"] + 1
            kembali keadaan["n"]
        kembali naik
    ayat utama:
        ucap(bersarang_mutasi())
        ucap(ganti_saudara())
        k = kamus_counter()
        ucap(k())
        ucap(k())
"""

HARAPAN_BERSARANG_MUTASI = "1\n1\n1\n1\n2\n1\n2\n"

PROGRAM = [
    ("pabrik counter + tangkapan hidup/bersarang",
     "pabrik.ones", PROGRAM_PABRIK, HARAPAN_PABRIK),
    ("pemeriksa menangkap batas amanah",
     "pemeriksa.ones", PROGRAM_PEMERIKSA, HARAPAN_PEMERIKSA),
    ("ayat sebagai nilai + tangkapan global hidup",
     "nilai.ones", PROGRAM_NILAI, HARAPAN_NILAI),
    ("mutasi tangkapan bersarang + ganti saudara",
     "bersarang.ones", PROGRAM_BERSARANG_MUTASI,
     HARAPAN_BERSARANG_MUTASI),
]


def main():
    folder = Path(tempfile.mkdtemp(prefix=".tmp-v05-", dir=ROOT / "tests"))
    env = dict(os.environ)
    env["THEONES_HISAB_LOG"] = str(folder / "hisab.log")
    try:
        print("== Closure capture: paritas bootstrap vs self-host ==")
        for nama, berkas, sumber, harapan in PROGRAM:
            jalur = folder / berkas
            jalur.write_text(sumber, encoding="utf-8")
            relatif = jalur.relative_to(ROOT)
            kode_b, keluar_b, galat_b = jalankan([relatif], env, timeout=30)
            kode_s, keluar_s, galat_s = jalankan(
                [SELFHOST, relatif], env, timeout=120)
            cek(f"{nama}: bootstrap sesuai harapan",
                kode_b == 0 and keluar_b == harapan,
                f"exit={kode_b} stdout={keluar_b!r} "
                f"stderr={galat_b.strip()!r}")
            cek(f"{nama}: self-host sama persis",
                kode_s == 0 and normalisasi(keluar_s) == normalisasi(keluar_b),
                f"exit={kode_s} stdout={keluar_s!r} "
                f"stderr={galat_s.strip()!r}")

        print("== Contoh lama tetap paritas ==")
        for berkas in ["sapa.ones", "waris.ones", "refrain.ones"]:
            kode_b, keluar_b, _ = jalankan(
                [ROOT / "examples" / berkas], env, timeout=30)
            kode_s, keluar_s, galat_s = jalankan(
                [SELFHOST, f"examples/{berkas}"], env, timeout=120)
            cek(f"self-host examples/{berkas} sama persis",
                kode_b == 0 and kode_s == 0
                and normalisasi(keluar_s) == normalisasi(keluar_b),
                f"exit={kode_s} stdout={keluar_s!r} "
                f"stderr={galat_s.strip()!r}")
    finally:
        shutil.rmtree(folder, ignore_errors=True)

    print(f"\nHasil: {lolos} lolos, {gagal} gagal")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
