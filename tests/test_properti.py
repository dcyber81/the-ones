#!/usr/bin/env python3
"""Tes properti THE ONES — bukti, bukan klaim.

Bukan contoh satu-satu: program dan masukan dibangkitkan acak (seed tetap,
bisa diulang persis) lalu invarian prinsipnya ditegaskan ratusan kali:

  1. amanah tidak pernah berubah, jalan apa pun yang dicoba
  2. data haram tidak pernah sampai ke ucap()/hisab/amanah-halal
     tanpa taubat() — termasuk lewat transformasi dan wadah
  3. pecahan waris selalu berjumlah tepat sebesar harta (tanpa pembulatan)
  4. zakat selalu eksak (mal, pertanian, fitrah)
  5. hisab selalu tercetak, lengkap, berurutan — juga saat program gagal
  6. program tanpa bismillah / tanpa niat selalu ditolak
  7. aritmetika pecahan selalu eksak

Jalankan:  python3 tests/test_properti.py
Keluar 0 bila semua invarian bertahan.
"""

import contextlib
import io
import random
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import theones  # noqa: E402

SEED = 20261211
acak = random.Random(SEED)

kasus = 0
gagal = []


def jalankan(sumber, direktori="."):
    """Jalankan sumber .ones di proses ini. Kembali (sukses, stdout, galat)."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            theones.jalankan_sumber(sumber, direktori=str(direktori))
        return True, buf.getvalue(), ""
    except theones.GalatTheOnes as galat:
        return False, buf.getvalue(), str(galat)


def tegaskan(nama, kondisi, detail=""):
    global kasus
    kasus += 1
    if not kondisi:
        gagal.append(f"{nama}: {detail}")


def program(isi, niat="uji properti"):
    badan = "\n".join("        " + baris for baris in isi)
    return (f'bismillah\nniat: "{niat}"\nsurah Uji:\n'
            f'    ayat utama:\n{badan}\n')


def teks_acak(panjang=None):
    huruf = "abcdefghijklmnopqrstuvwxyz"
    return "".join(acak.choice(huruf)
                   for _ in range(panjang or acak.randint(3, 12)))


# ---------------------------------------------------------------------------
print("== 1. Amanah tidak pernah berubah ==")
for i in range(150):
    nama = "titipan_" + teks_acak(5)
    nilai = acak.randint(-10**9, 10**9)
    cara = acak.choice([
        f"{nama} = {acak.randint(0, 999)}",
        f"amanah {nama} = {acak.randint(0, 999)}",
        f"{nama} = {nama} + 1",
        f"ulangi 3 kali:\n            {nama} = {nama} + 1",
        f"jika benar maka:\n            {nama} = 0",
    ])
    isi = [f"amanah {nama} = {nilai}", f"ucap({nama})"] \
        + cara.split("\n") + [f'ucap("BOCOR")']
    sukses, keluar, galat = jalankan(program(isi))
    tegaskan("amanah berubah", not sukses and "BOCOR" not in keluar
             and keluar.strip() == str(nilai),
             f"nilai={nilai} cara={cara!r} keluar={keluar!r} galat={galat!r}")
    # Membaca amanah berkali-kali selalu nilai yang sama.
    sukses, keluar, _ = jalankan(program(
        [f"amanah {nama} = {nilai}",
         f"ucap({nama} + {nama} - {nama})"]))
    tegaskan("amanah dibaca berubah", sukses
             and keluar.strip() == str(nilai), keluar)

# ---------------------------------------------------------------------------
print("== 2. Haram tidak pernah sampai ucap tanpa taubat ==")
for i in range(200):
    rahasia = "RAHASIA" + teks_acak(8).upper()
    bentuk = acak.choice([
        f'ucap(haram("{rahasia}"))',
        f'ucap(haram("{rahasia}") + "!")',
        f'ucap("x" + haram("{rahasia}"))',
        f'ucap(huruf_besar(haram("{rahasia.lower()}")))',
        f'ucap(potong(haram("{rahasia}"), 0, 4))',
        f'ucap(ganti(haram("{rahasia}"), "A", "B"))',
        f'x = [1, haram("{rahasia}")]\n        ucap(x[1])',
        f'x = {{"k": haram("{rahasia}")}}\n        ucap(x["k"])',
        f'x = tambah([], haram("{rahasia}"))\n        ucap(x[0])',
        f'ucap(gabung([haram("{rahasia}")], "-"))',
        f'hisab.catat(haram("{rahasia}"))',
        f'amanah bersih: halal = haram("{rahasia}")',
        f'ucap(teks(haram({acak.randint(1000, 9999)})))',
    ])
    sukses, keluar, galat = jalankan(program(bentuk.split("\n")))
    tegaskan("haram lolos", not sukses and rahasia not in keluar
             and rahasia.lower() not in keluar.lower().replace(
                 "data haram", ""),
             f"bentuk={bentuk!r} keluar={keluar!r}")
    # Jalan yang sah: tabayyun dengan pemeriksa, lalu taubat.
    sukses, keluar, _ = jalankan(
        'bismillah\nniat: "uji properti"\nsurah Uji:\n'
        '    ayat pemeriksa(x):\n'
        '        kembali panjang(teks(x)) > 0\n'
        '    ayat utama:\n'
        f'        data = haram("{rahasia}")\n'
        '        tabayyun(data, pemeriksa)\n'
        '        ucap(taubat(data))\n')
    tegaskan("taubat tidak membuka jalan sah",
             sukses and rahasia in keluar, keluar)

# ---------------------------------------------------------------------------
print("== 3. Waris: total bagian selalu tepat sebesar harta ==")


def bagian_tetap(istri, suami, ibu, ayah, laki, perempuan):
    """Jumlah pecahan tetap (untuk menyaring kasus 'aul yang memang
    di luar cakupan pustaka waris sederhana — didokumentasikan)."""
    ada_anak = laki + perempuan > 0
    total = Fraction(0)
    if istri:
        total += Fraction(1, 8) if ada_anak else Fraction(1, 4)
    if suami:
        total += Fraction(1, 4) if ada_anak else Fraction(1, 2)
    if ibu:
        total += Fraction(1, 6) if ada_anak else Fraction(1, 3)
    if ayah and ada_anak:
        total += Fraction(1, 6)
    if laki == 0 and perempuan:
        total += Fraction(1, 2) if perempuan == 1 else Fraction(2, 3)
    return total


teruji_waris = 0
percobaan = 0
while teruji_waris < 200 and percobaan < 4000:
    percobaan += 1
    harta = acak.choice([acak.randint(1, 10**6),
                         acak.randint(10**8, 10**12),
                         999999937, 120000001, 7, 1])
    istri = acak.random() < 0.4
    suami = (not istri) and acak.random() < 0.4
    ibu, ayah = acak.random() < 0.6, acak.random() < 0.6
    laki, perempuan = acak.randint(0, 5), acak.randint(0, 5)
    if not (istri or suami or ibu or ayah or laki or perempuan):
        continue
    if bagian_tetap(istri, suami, ibu, ayah, laki, perempuan) > 1:
        continue  # kasus 'aul: di luar cakupan, bukan dibulatkan diam-diam
    sumber = (
        'bismillah\nniat: "uji waris properti"\nsurah Uji:\n'
        '    impor "pustaka/waris.ones"\n'
        '    ayat utama:\n'
        f'        b = hitung_waris({harta}, '
        f'{"benar" if istri else "salah"}, '
        f'{"benar" if suami else "salah"}, '
        f'{"benar" if ibu else "salah"}, '
        f'{"benar" if ayah else "salah"}, {laki}, {perempuan})\n'
        '        untuk setiap k dalam b:\n'
        '            ucap(k + "=" + teks(b[k]))\n')
    sukses, keluar, galat = jalankan(sumber, direktori=ROOT)
    total = Fraction(0)
    desimal = False
    for baris in keluar.splitlines():
        kunci, _, nilai = baris.partition("=")
        if kunci.startswith("setiap_"):
            continue
        desimal = desimal or "." in nilai
        total += Fraction(nilai)
    teruji_waris += 1
    tegaskan("waris tidak tepat", sukses and total == harta
             and not desimal,
             f"harta={harta} keluarga=({istri},{suami},{ibu},{ayah},"
             f"{laki},{perempuan}) total={total} keluar={keluar!r} "
             f"galat={galat!r}")

# ---------------------------------------------------------------------------
print("== 4. Zakat selalu eksak ==")
for i in range(200):
    harga_emas = acak.randint(500_000, 2_000_000)
    nisab = 85 * harga_emas
    harta = acak.choice([acak.randint(0, nisab - 1),
                         nisab, acak.randint(nisab, 10**12)])
    hasil_kg = acak.choice([acak.randint(0, 652), 653,
                            acak.randint(653, 100_000)])
    diairi = acak.random() < 0.5
    jiwa = acak.randint(1, 20)
    harga_beras = acak.randint(8_000, 25_000)
    sumber = (
        'bismillah\nniat: "uji zakat properti"\nsurah Uji:\n'
        '    impor "pustaka/zakat.ones"\n'
        '    ayat utama:\n'
        f'        ucap(zakat_mal({harta}, {harga_emas}))\n'
        f'        ucap(zakat_pertanian({hasil_kg}, '
        f'{"benar" if diairi else "salah"}))\n'
        f'        ucap(zakat_fitrah({jiwa}, {harga_beras}))\n')
    sukses, keluar, galat = jalankan(sumber, direktori=ROOT)
    baris = keluar.splitlines()
    harap_mal = Fraction(harta, 40) if harta >= nisab else Fraction(0)
    harap_tani = (Fraction(0) if hasil_kg < 653 else
                  Fraction(hasil_kg, 20) if diairi
                  else Fraction(hasil_kg, 10))
    harap_fitrah = Fraction(jiwa * 5, 2) * harga_beras
    ok = sukses and len(baris) == 3 and all(
        Fraction(b) == h for b, h in
        zip(baris, [harap_mal, harap_tani, harap_fitrah]))
    tegaskan("zakat tidak eksak", ok,
             f"harta={harta} emas={harga_emas} kg={hasil_kg} "
             f"diairi={diairi} keluar={keluar!r} galat={galat!r}")

# ---------------------------------------------------------------------------
print("== 5. Hisab selalu tercetak, lengkap, berurutan ==")
for i in range(120):
    n = acak.randint(1, 12)
    catatan = [f"catatan-{i}-{j}-{teks_acak(4)}" for j in range(n)]
    isi = [f'hisab.catat("{c}")' for c in catatan]
    gagal_di_tengah = acak.random() < 0.5
    if gagal_di_tengah:
        isi.append("ucap(1 / 0)")
    sukses, keluar, _ = jalankan(program(isi))
    posisi = [keluar.find(f"{j + 1}. {c}") for j, c in enumerate(catatan)]
    tegaskan("hisab hilang/tidak urut",
             "=== HISAB ===" in keluar
             and all(p >= 0 for p in posisi)
             and posisi == sorted(posisi)
             and sukses != gagal_di_tengah,
             f"n={n} gagal={gagal_di_tengah} keluar={keluar!r}")

# ---------------------------------------------------------------------------
print("== 6. Tanpa bismillah / tanpa niat selalu ditolak ==")
for i in range(160):
    niat = teks_acak()
    varian = acak.choice([
        # tanpa bismillah
        f'niat: "{niat}"\nsurah Uji:\n    ayat utama:\n'
        '        ucap("hai")\n',
        # tanpa niat
        'bismillah\nsurah Uji:\n    ayat utama:\n        ucap("hai")\n',
        # niat kosong
        'bismillah\nniat: ""\nsurah Uji:\n    ayat utama:\n'
        '        ucap("hai")\n',
        # bismillah sesudah surah
        f'niat: "{niat}"\nsurah Uji:\n    ayat utama:\n'
        '        ucap("hai")\nbismillah\n',
    ])
    sukses, keluar, galat = jalankan(varian)
    tegaskan("program tanpa awal sah diterima",
             not sukses and "hai" not in keluar,
             f"varian={varian!r} keluar={keluar!r}")
    # Dengan keduanya: diterima.
    sukses, keluar, _ = jalankan(program(['ucap("hai")'], niat=niat))
    tegaskan("program sah ditolak", sukses and "hai" in keluar, keluar)

# ---------------------------------------------------------------------------
print("== 7. Aritmetika pecahan selalu eksak ==")
for i in range(200):
    a, b = acak.randint(-1000, 1000), acak.randint(1, 997)
    c, d = acak.randint(-1000, 1000), acak.randint(1, 991)
    harta = acak.randint(1, 10**12)
    isi = [
        f"ucap(pecahan({a}, {b}) + pecahan({c}, {d}))",
        f"ucap(pecahan({a}, {b}) * pecahan({c}, {d}))",
        # membagi harta ke pecahan-pecahan yang berjumlah 1: kembali utuh
        f"ucap({harta} * pecahan(1, 8) + {harta} * pecahan(1, 6) "
        f"+ {harta} * pecahan(17, 24))",
    ]
    sukses, keluar, galat = jalankan(program(isi))
    baris = keluar.splitlines()
    ok = sukses and len(baris) == 3 \
        and Fraction(baris[0]) == Fraction(a, b) + Fraction(c, d) \
        and Fraction(baris[1]) == Fraction(a, b) * Fraction(c, d) \
        and Fraction(baris[2]) == harta and "." not in keluar
    tegaskan("pecahan tidak eksak", ok,
             f"a={a}/{b} c={c}/{d} harta={harta} keluar={keluar!r} "
             f"galat={galat!r}")

# ---------------------------------------------------------------------------
print("== 8. Jalan pintas bypass selalu ditolak ==")
for i in range(120):
    rahasia = "BYPASS" + teks_acak(8).upper()
    cara = acak.choice([
        f'ucap(halal(haram("{rahasia}")))',
        f'ucap(taubat(haram("{rahasia}")))',
        f'data = haram("{rahasia}")\n        tabayyun(data)\n'
        '        ucap(taubat(data))',
        f'data = haram("{rahasia}")\n        ucap(taubat(data, "sql"))',
        f'amanah titipan = [{acak.randint(1, 99)}]\n'
        '        alias = titipan\n        alias[0] = 0',
        f'amanah titipan = {{"k": [{acak.randint(1, 99)}]}}\n'
        '        alias = titipan["k"]\n        alias[0] = 0',
        'amanah titipan = [1]\n        alias = titipan\n'
        '        ucap(tambah(alias, 2))',
        'ucap(baca_berkas("../rahasia.txt"))',
        'ucap(baca_berkas("/etc/passwd"))',
    ])
    sukses, keluar, galat = jalankan(program(cara.split("\n")),
                                     direktori=ROOT / "examples")
    tegaskan("bypass lolos", not sukses and rahasia not in keluar,
             f"cara={cara!r} keluar={keluar!r} galat={galat!r}")
    # Sanitasi per konteks menetralkan payload.
    payload = acak.choice(["'; DROP TABLE t; --", "$(rm -rf /)",
                           "<script>alert(1)</script>", "a'b;c"])
    sumber = (
        'bismillah\nniat: "uji sanitasi"\nsurah Uji:\n'
        '    ayat pemeriksa(x):\n'
        '        kembali panjang(teks(x)) > 0\n'
        '    ayat utama:\n'
        f'        data = haram({payload!r})\n'
        '        tabayyun(data, pemeriksa)\n'
        '        ucap(taubat(data, "sql"))\n'
        '        ucap(taubat(data, "shell"))\n'
        '        ucap(taubat(data, "html"))\n')
    # repr Python memakai kutip tunggal; lexer menerima keduanya,
    # tetapi payload berkutip tunggal perlu escape: pakai json.
    import json as _json
    sumber = sumber.replace(repr(payload), _json.dumps(payload))
    sukses, keluar, galat = jalankan(sumber)
    baris = keluar.splitlines()
    ok = sukses and len(baris) == 3 and ";" not in baris[0] \
        and "--" not in baris[0] and baris[1].startswith("'") \
        and baris[1].endswith("'") and "<script>" not in baris[2]
    tegaskan("sanitasi konteks gagal", ok,
             f"payload={payload!r} keluar={keluar!r} galat={galat!r}")

# ---------------------------------------------------------------------------
print(f"\nSeed {SEED}: {kasus} kasus properti, "
      f"{kasus - len(gagal)} invarian bertahan, {len(gagal)} gagal")
for g in gagal[:20]:
    print("  GAGAL", g)
if not gagal:
    print("LOLOS — semua invarian bertahan di semua kasus acak.")
sys.exit(1 if gagal else 0)
