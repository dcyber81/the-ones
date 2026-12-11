#!/usr/bin/env python3
"""Tes pustaka baru THE ONES: hijriah tabular + waris lengkap.

Jalankan dari root repo:  python3 tests/test_pustaka_baru.py

Jangkar hijriah adalah nilai kalender TABULAR sipil (epoch
JDN 1948440), dihitung dari algoritmanya sendiri — bukan tanggal
rukyat/resmi, yang dapat berbeda 1-2 hari (mis. 1 Muharram 1447 H
tabular = 27 Juni 2025, kalender resmi lazimnya 26 Juni 2025;
1 Ramadan 1446 H tabular = 1 Maret 2025, kebetulan sama dengan
yang resmi). Kasus waris adalah contoh klasik faraidh; pustaka
ini alat belajar, bukan fatwa.
"""

import contextlib
import io
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import theones  # noqa: E402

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


def jalankan(isi):
    """Jalankan badan ayat utama yang mengimpor kedua pustaka.

    Mengembalikan dict kunci=nilai dari baris keluaran "kunci=nilai".
    """
    badan = "\n".join("        " + baris for baris in isi)
    sumber = (
        'bismillah\nniat: "uji pustaka baru"\nsurah Uji:\n'
        '    impor "pustaka/hijriah.ones"\n'
        '    impor "pustaka/waris.ones"\n'
        f"    ayat utama:\n{badan}\n")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        theones.jalankan_sumber(sumber, direktori=str(ROOT))
    hasil = {}
    for baris in buf.getvalue().splitlines():
        kunci, pisah, nilai = baris.partition("=")
        if pisah:
            hasil[kunci.strip()] = nilai.strip()
    return hasil


def waris_lengkap(harta, istri=False, suami=False, ibu=False, ayah=False,
                  anak_laki=0, anak_perempuan=0, kakek=False, nenek=0,
                  kandung_laki=0, kandung_perempuan=0,
                  seayah_laki=0, seayah_perempuan=0, seibu=0):
    def b(x):
        return "benar" if x else "salah"
    argumen = ", ".join([
        str(harta), b(istri), b(suami), b(ibu), b(ayah),
        str(anak_laki), str(anak_perempuan), b(kakek), str(nenek),
        str(kandung_laki), str(kandung_perempuan),
        str(seayah_laki), str(seayah_perempuan), str(seibu)])
    return jalankan([
        f"b = hitung_waris_lengkap({argumen})",
        "untuk setiap k dalam b:",
        '    ucap(k + "=" + teks(b[k]))',
    ])


def jumlah_bagian(b):
    """Jumlah semua jumlah uang (bukan kunci keterangan/setiap_*)."""
    total = Fraction(0)
    for kunci, nilai in b.items():
        if kunci.startswith("setiap_") or kunci in (
                "aul", "radd", "total_bagian_tetap"):
            continue
        total += Fraction(nilai)
    return total


print("== Hijriah tabular: jangkar ==")
h = jalankan([
    'm = hijriah_ke_masehi(1, 1, 1)',
    'ucap("epoch=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
    ' + "-" + teks(m["tanggal"]))',
    'm = hijriah_ke_masehi(1446, 1, 1)',
    'ucap("muharram1446=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
    ' + "-" + teks(m["tanggal"]))',
    'm = hijriah_ke_masehi(1447, 1, 1)',
    'ucap("muharram1447=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
    ' + "-" + teks(m["tanggal"]))',
    'm = hijriah_ke_masehi(1446, 9, 1)',
    'ucap("ramadan1446=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
    ' + "-" + teks(m["tanggal"]))',
    'm = hijriah_ke_masehi(1445, 9, 1)',
    'ucap("ramadan1445=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
    ' + "-" + teks(m["tanggal"]))',
    'm = hijriah_ke_masehi(1447, 9, 1)',
    'ucap("ramadan1447=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
    ' + "-" + teks(m["tanggal"]))',
    'ucap("format=" + format_hijriah(1447, 9, 1))',
    'ucap("bulan9=" + nama_bulan_hijriah(9))',
    'ucap("bulan13=" + nama_bulan_hijriah(13))',
    'ucap("kabisat1447=" + teks(apakah_kabisat_hijriah(1447)))',
    'ucap("kabisat1446=" + teks(apakah_kabisat_hijriah(1446)))',
    'ucap("hari1447=" + teks(hari_dalam_tahun_hijriah(1447)))',
    'ucap("hari1446=" + teks(hari_dalam_tahun_hijriah(1446)))',
    'ucap("dzulhijjah1447=" + teks(hari_dalam_bulan_hijriah(1447, 12)))',
    'ucap("dzulhijjah1446=" + teks(hari_dalam_bulan_hijriah(1446, 12)))',
    'ucap("ramadan_awal=" + teks(apakah_ramadan(2025, 3, 1)))',
    'ucap("sebelum_ramadan=" + teks(apakah_ramadan(2025, 2, 28)))',
    'ucap("ramadan_akhir=" + teks(apakah_ramadan(2025, 3, 30)))',
    'ucap("syawal=" + teks(apakah_ramadan(2025, 3, 31)))',
    # satu siklus 30 tahun tepat 10631 hari
    "total = 0",
    "tahun = 1441",
    "ulangi selama tahun <= 1470:",
    "    total = total + hari_dalam_tahun_hijriah(tahun)",
    "    tahun = tahun + 1",
    'ucap("siklus30=" + teks(total))',
])
cek("epoch 1/1/1 H = 19-7-622 Gregorian proleptik",
    h.get("epoch") == "622-7-19", str(h))
cek("1 Muharram 1446 tabular = 8 Juli 2024 (resmi: 7 Juli)",
    h.get("muharram1446") == "2024-7-8", str(h))
cek("1 Muharram 1447 tabular = 27 Juni 2025 (resmi: 26 Juni)",
    h.get("muharram1447") == "2025-6-27", str(h))
cek("1 Ramadan 1446 tabular = 1 Maret 2025",
    h.get("ramadan1446") == "2025-3-1", str(h))
cek("1 Ramadan 1445 tabular = 11 Maret 2024",
    h.get("ramadan1445") == "2024-3-11", str(h))
cek("1 Ramadan 1447 tabular = 18 Februari 2026",
    h.get("ramadan1447") == "2026-2-18", str(h))
cek("format_hijriah", h.get("format") == "1 Ramadan 1447 H", str(h))
cek("nama bulan 9 / di luar rentang",
    h.get("bulan9") == "Ramadan"
    and h.get("bulan13") == "bulan tidak dikenal", str(h))
cek("1447 kabisat (355, Dzulhijjah 30), 1446 biasa (354, 29)",
    h.get("kabisat1447") == "benar" and h.get("kabisat1446") == "salah"
    and h.get("hari1447") == "355" and h.get("hari1446") == "354"
    and h.get("dzulhijjah1447") == "30"
    and h.get("dzulhijjah1446") == "29", str(h))
cek("apakah_ramadan batas awal/akhir (tabular)",
    h.get("ramadan_awal") == "benar"
    and h.get("sebelum_ramadan") == "salah"
    and h.get("ramadan_akhir") == "benar"
    and h.get("syawal") == "salah", str(h))
cek("siklus 30 tahun = 10631 hari", h.get("siklus30") == "10631", str(h))

print("== Hijriah tabular: pulang-pergi (round-trip) ==")
tanggal_masehi = [(2024, 2, 29), (2024, 12, 31), (2025, 1, 1),
                  (2025, 6, 26), (2025, 6, 27), (2026, 12, 11),
                  (2000, 1, 1), (1979, 11, 20)]
isi = []
for i, (t, b, d) in enumerate(tanggal_masehi):
    isi += [
        f"h = masehi_ke_hijriah({t}, {b}, {d})",
        'm = hijriah_ke_masehi(h["tahun"], h["bulan"], h["tanggal"])',
        f'ucap("m{i}=" + teks(m["tahun"]) + "-" + teks(m["bulan"])'
        ' + "-" + teks(m["tanggal"]))',
    ]
tanggal_hijriah = [(1446, 1, 1), (1447, 12, 30), (1446, 12, 29),
                   (1447, 9, 30), (1, 1, 1), (1500, 6, 15)]
for i, (t, b, d) in enumerate(tanggal_hijriah):
    isi += [
        f"m = hijriah_ke_masehi({t}, {b}, {d})",
        'h = masehi_ke_hijriah(m["tahun"], m["bulan"], m["tanggal"])',
        f'ucap("h{i}=" + teks(h["tahun"]) + "-" + teks(h["bulan"])'
        ' + "-" + teks(h["tanggal"]))',
    ]
h = jalankan(isi)
for i, (t, b, d) in enumerate(tanggal_masehi):
    cek(f"masehi {t}-{b}-{d} pulang-pergi",
        h.get(f"m{i}") == f"{t}-{b}-{d}", str(h))
for i, (t, b, d) in enumerate(tanggal_hijriah):
    cek(f"hijriah {t}-{b}-{d} pulang-pergi",
        h.get(f"h{i}") == f"{t}-{b}-{d}", str(h))

print("== Waris lengkap: 'aul, radd, kalalah, nenek, kakek ==")
# 'Aul klasik: suami 1/2 + 2 saudari kandung 2/3 + ibu 1/6 = 8/6,
# dinaikkan penyebutnya ke 8: suami 3/8, saudari 4/8, ibu 1/8.
b = waris_lengkap(8, suami=True, ibu=True, kandung_perempuan=2)
cek("'aul suami+2 saudari kandung+ibu (3/8, 4/8, 1/8)",
    b.get("suami") == "3" and b.get("saudara_kandung_perempuan") == "4"
    and b.get("setiap_saudara_kandung_perempuan") == "2"
    and b.get("ibu") == "1" and b.get("aul") == "benar"
    and b.get("radd") == "salah"
    and Fraction(b.get("total_bagian_tetap", "0")) == Fraction(4, 3)
    and jumlah_bagian(b) == 8, str(b))

# Radd: anak perempuan 1/2 + ibu 1/6 = 2/3, kelebihan 1/3 kembali
# proporsional 3:1 -> anak perempuan 3/4, ibu 1/4.
b = waris_lengkap(4, ibu=True, anak_perempuan=1)
cek("radd anak perempuan+ibu (3/4, 1/4)",
    b.get("anak_perempuan") == "3" and b.get("ibu") == "1"
    and b.get("radd") == "benar" and b.get("aul") == "salah"
    and jumlah_bagian(b) == 4, str(b))

# Kalalah saudara seibu tepat habis: suami 1/2 + 1 seibu 1/6
# + ibu 1/3 = 1 (satu saudara belum menurunkan ibu).
b = waris_lengkap(6, suami=True, ibu=True, seibu=1)
cek("kalalah 1 saudara seibu 1/6",
    b.get("suami") == "3" and b.get("saudara_seibu") == "1"
    and b.get("ibu") == "2" and b.get("radd") == "salah"
    and jumlah_bagian(b) == 6, str(b))

# Kalalah 2 saudara seibu berbagi 1/3, lalu radd (pasangan tidak
# ikut radd): suami 1/2 tetap, seibu naik dari 1/3 menjadi 1/2.
b = waris_lengkap(4, suami=True, seibu=2)
cek("kalalah 2 saudara seibu berbagi 1/3 + radd",
    b.get("suami") == "2" and b.get("saudara_seibu") == "2"
    and b.get("setiap_saudara_seibu") == "1"
    and b.get("radd") == "benar" and jumlah_bagian(b) == 4, str(b))

# Nenek 1/6 di samping istri 1/8, sisa untuk anak laki-laki.
b = waris_lengkap(24, istri=True, anak_laki=1, nenek=1)
cek("nenek 1/6",
    b.get("istri") == "3" and b.get("nenek") == "4"
    and b.get("anak_laki") == "17" and jumlah_bagian(b) == 24, str(b))

# Nenek terhalang ibu; radd anak perempuan+ibu seperti di atas.
b = waris_lengkap(4, ibu=True, anak_perempuan=1, nenek=1)
cek("nenek terhalang oleh ibu (0)",
    b.get("nenek") == "0" and b.get("anak_perempuan") == "3"
    and b.get("ibu") == "1", str(b))

# Kakek sebagai ashabah menggantikan ayah: istri 1/4, kakek sisa.
b = waris_lengkap(4, istri=True, kakek=True)
cek("kakek ashabah (sisa sesudah istri)",
    b.get("istri") == "1" and b.get("kakek") == "3"
    and jumlah_bagian(b) == 4, str(b))

# Kakek bersama anak perempuan: 1/6 + sisa = 1/2, anak 1/2.
b = waris_lengkap(2, anak_perempuan=1, kakek=True)
cek("kakek 1/6 + sisa bersama anak perempuan",
    b.get("anak_perempuan") == "1" and b.get("kakek") == "1", str(b))

# Kakek terhalang ayah.
b = waris_lengkap(4, istri=True, ayah=True, kakek=True)
cek("kakek terhalang oleh ayah (0), ayah ambil sisa",
    b.get("kakek") == "0" and b.get("ayah") == "3"
    and b.get("istri") == "1", str(b))

# Saudari kandung ashabah ma'a al-ghayr bersama anak perempuan.
b = waris_lengkap(2, anak_perempuan=1, kandung_perempuan=1)
cek("saudari kandung ambil sisa bersama anak perempuan",
    b.get("anak_perempuan") == "1"
    and b.get("saudara_kandung_perempuan") == "1", str(b))

# Takmilah: saudari kandung 1/2 + saudari seayah 1/6 + saudara
# seibu 1/6 + ibu 1/6 (tiga saudara menurunkan ibu) = 1.
b = waris_lengkap(6, ibu=True, kandung_perempuan=1,
                  seayah_perempuan=1, seibu=1)
cek("takmilah saudari seayah 1/6",
    b.get("saudara_kandung_perempuan") == "3"
    and b.get("saudara_seayah_perempuan") == "1"
    and b.get("saudara_seibu") == "1" and b.get("ibu") == "1"
    and jumlah_bagian(b) == 6, str(b))

# Ibu turun ke 1/6 oleh dua saudara; saudara kandung ashabah 2:1.
b = waris_lengkap(6, ibu=True, kandung_laki=2)
cek("ibu 1/6 karena 2 saudara, saudara ambil sisa",
    b.get("ibu") == "1" and b.get("saudara_kandung_laki") == "5"
    and Fraction(b.get("setiap_saudara_kandung_laki", "0"))
    == Fraction(5, 2), str(b))

# Saudara terhalang ayah tetapi tetap menurunkan ibu ke 1/6.
b = waris_lengkap(6, ibu=True, ayah=True, kandung_laki=2)
cek("saudara terhalang ayah (0), ibu tetap 1/6",
    b.get("saudara_kandung_laki") == "0" and b.get("ibu") == "1"
    and b.get("ayah") == "5", str(b))

# Hanya istri: tidak ada radd ke pasangan (jumhur), sisa dilaporkan.
b = waris_lengkap(4, istri=True)
cek("istri saja: 1/4, sisa 3/4 tanpa radd",
    b.get("istri") == "1" and b.get("sisa") == "3"
    and b.get("radd") == "salah" and jumlah_bagian(b) == 4, str(b))

# Tanpa ahli waris sama sekali: semua sisa.
b = waris_lengkap(10)
cek("tanpa ahli waris: sisa = harta",
    b.get("sisa") == "10" and jumlah_bagian(b) == 10, str(b))

print("== Waris lama: regresi hitung_waris ==")
b = jalankan([
    "b = hitung_waris(120000000, benar, salah, benar, salah, 1, 0)",
    "untuk setiap k dalam b:",
    '    ucap(k + "=" + teks(b[k]))',
])
cek("hitung_waris istri+ibu+anak laki-laki",
    b.get("istri") == "15000000" and b.get("ibu") == "20000000"
    and b.get("anak_laki") == "85000000", str(b))

b = jalankan([
    "b = hitung_waris(240, salah, benar, benar, benar, 0, 0)",
    "untuk setiap k dalam b:",
    '    ucap(k + "=" + teks(b[k]))',
])
cek("hitung_waris 'umariyyatain suami+ibu+ayah",
    b.get("suami") == "120" and b.get("ibu") == "40"
    and b.get("ayah") == "80", str(b))

b = jalankan([
    "b = hitung_waris(12, salah, benar, benar, salah, 0, 2)",
    "untuk setiap k dalam b:",
    '    ucap(k + "=" + teks(b[k]))',
])
cek("hitung_waris lama: 'aul tetap sisa negatif jujur",
    b.get("suami") == "3" and b.get("ibu") == "2"
    and b.get("anak_perempuan") == "8" and b.get("sisa") == "-1",
    str(b))

print(f"\n{lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
