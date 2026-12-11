#!/usr/bin/env python3
"""Tes THE ONES: contoh program + kasus galat.

Jalankan dari root repo:  python3 tests/run_tests.py
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTERPRETER = ROOT / "theones.py"

lolos = 0
gagal = 0


def jalankan_file(path):
    hasil = subprocess.run(
        [sys.executable, str(INTERPRETER), str(path)],
        capture_output=True, text=True, timeout=30)
    return hasil.returncode, hasil.stdout, hasil.stderr


def jalankan_dengan_argumen(args, timeout=30):
    hasil = subprocess.run(
        [sys.executable, str(INTERPRETER)] + [str(a) for a in args],
        capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    return hasil.returncode, hasil.stdout, hasil.stderr


def jalankan_sumber(sumber):
    with tempfile.NamedTemporaryFile(
            "w", suffix=".ones", delete=False, encoding="utf-8") as f:
        f.write(sumber)
        path = f.name
    try:
        return jalankan_file(path)
    finally:
        Path(path).unlink(missing_ok=True)


def normalisasi(keluar):
    """Baris hisab membawa timestamp+hash yang memang berbeda tiap
    jalan; normalkan untuk perbandingan output self-host."""
    return re.sub(r" \[[^\]]*#[0-9a-f]{12}\]", "", keluar)


def cek(nama, kondisi, detail=""):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}  {detail}")


print("== Contoh program ==")
harapan = {
    "sapa.ones": ["Assalamualaikum, Miftah", "=== HISAB ==="],
    "waris.ones": ["Istri (1/8): Rp15000000", "Ibu (1/6): Rp20000000",
                   "Anak laki-laki (sisa): Rp85000000",
                   "Timbangan lurus"],
    "refrain.ones": ["Fabiayyi ala'i rabbikuma tukadzdziban",
                     "Nikmat: rezeki hari ini"],
    "amanah.ones": ["Kiriman belum terverifikasi", "Pesan aman:",
                    "Tertangkap tawakkal:", "=== HISAB ==="],
    "belajar-01.ones": ["Assalamualaikum!", "Namaku Fatimah",
                        "Cita-citaku: hafizah dan programmer"],
    "belajar-02.ones": ["MasyaAllah, hafalanmu sudah 7 surah!",
                        "Subhanallah", "- Al-Fatihah"],
    "belajar-03.ones": ["Kabar belum terverifikasi",
                        "Temanku ada 3: Aisyah, Maryam, Khadijah"],
    "impor-utama.ones": ["Assalamualaikum, Miftah!",
                         "Assalamualaikum, para pembelajar THE ONES!"],
    "zakat.ones": ["Nisab zakat mal: Rp85000000",
                   "Zakat mal: Rp2500000",
                   "Zakat fitrah 4 jiwa: 10 kg makanan pokok"],
    "kamus.ones": ["Fatimah tinggal di Jakarta",
                   "Kunci kamus: [nama, umur, kota, hafalan]",
                   "Bagian anak laki-laki: Rp85000000"],
    "untuk-setiap.ones": ["Alhamdulillah atas nikmat iman",
                          "Ar-Rahman: proses",
                          "Faktorial 5 = 120", "FPB(24, 36) = 12",
                          "17 adalah bilangan prima",
                          "Bahasa Pemrograman The Ones"],
    "belajar-04.ones": ["nama: Fatimah", "1/3 + 1/6 = 1/2",
                        "Rp15000000"],
    "muamalah.ones": ["Akad jelas: 10 kg beras seharga Rp150000",
                      "indikasi riba",
                      "Sisa utang Bilal: Rp300000 (belum_lunas)",
                      "Utang Bilal: lunas",
                      "Timbangan adil: 10 kg diminta, 10 kg diberikan",
                      "Bagi hasil pemilik modal: Rp600000"],
    "ibadah.ones": ["Total rakaat fardhu sehari: 17",
                    "Fidyah 3 hari: Rp75000",
                    "Kafarat sumpah memberi makan 10 orang: Rp250000",
                    "Kafarat zhihar memberi makan 60 orang: Rp1500000",
                    "wukuf di Arafah pada 9 Dzulhijjah"],
    "manajemen-yusuf.ones": ["Tahun 7: panen 130, disimpan 50, lumbung 350",
                             "Tahun 14: panen 20, diambil 50, lumbung 0",
                             "Benih amanah tetap terjaga: 10 satuan",
                             "Timbangan lurus: simpanan tepat menutup masa sulit"],
}
for nama_file, potongan in harapan.items():
    kode, keluar, galat = jalankan_file(ROOT / "examples" / nama_file)
    cek(f"{nama_file} berjalan (exit 0)", kode == 0, galat.strip())
    for p in potongan:
        cek(f"{nama_file} memuat {p!r}", p in keluar)

print("== Kasus galat ==")
kasus = [
    ("tanpa bismillah ditolak",
     'niat: "uji"\nsurah Uji:\n    ayat utama:\n        ucap("hai")\n',
     "bismillah"),
    ("tanpa niat ditolak",
     'bismillah\nsurah Uji:\n    ayat utama:\n        ucap("hai")\n',
     "niat"),
    ("amanah tidak boleh diubah",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        amanah x = 1\n        x = 2\n',
     "amanah"),
    ("data haram tidak boleh diucapkan",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        ucap(haram("kotor"))\n',
     "haram"),
    ("data haram tidak boleh masuk amanah halal",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        amanah bersih: halal = haram("kotor")\n',
     "haram"),
    ("variabel belum dideklarasikan",
     'bismillah\nniat: "uji"\nsurah Uji:\n    ayat utama:\n'
     '        ucap(belum_ada)\n',
     "belum dideklarasikan"),
]
for nama, sumber, potongan in kasus:
    kode, keluar, galat = jalankan_sumber(sumber)
    cek(nama, kode != 0 and potongan in galat,
        f"exit={kode} stderr={galat.strip()!r}")

print("== Perilaku bahasa ==")
kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji loop dan fungsi"\nsurah Uji:\n'
    '    ayat kuadrat(n):\n        kembali n * n\n'
    '    ayat pemeriksa(x):\n        kembali panjang(teks(x)) > 0\n'
    '    ayat utama:\n'
    '        total = 0\n'
    '        ulangi 4 kali:\n            total = total + kuadrat(2)\n'
    '        ucap(total)\n'
    '        i = 0\n'
    '        ulangi selama i < 3:\n            i = i + 1\n'
    '        ucap(i)\n'
    '        data = haram("x")\n'
    '        tabayyun(data, pemeriksa)\n'
    '        jika tabayyun(taubat(data)) maka:\n'
    '            ucap("terverifikasi")\n')
cek("loop, fungsi, tabayyun+taubat", kode == 0
    and "16" in keluar and "3" in keluar and "terverifikasi" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji tawakkal"\nsurah Uji:\n    ayat utama:\n'
    '        tawakkal:\n            ucap(1 / 0)\n'
    '        jika_gagal galat:\n            ucap("tertangkap: " + galat)\n'
    '        ucap("program lanjut")\n')
cek("tawakkal menangkap galat, program lanjut",
    kode == 0 and "tertangkap:" in keluar and "program lanjut" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

print("== Program kerja ==")
kode, keluar, galat = jalankan_file(ROOT / "kerja" / "audit-minerva.ones")
cek("audit-minerva.ones berjalan (exit 0)", kode == 0, galat.strip())
for p in ["Target: Minerva", "Checklist: 6 dari 7 lolos",
          "1. P1 origin spoof", "Klaim luar belum terverifikasi",
          "=== HISAB ==="]:
    cek(f"audit-minerva.ones memuat {p!r}", p in keluar)

print("== Fitur v0.2 ==")
kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji daftar dan teks"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        d = tambah([1, 2], 3)\n'
    '        ucap(panjang(d))\n'
    '        ucap(gabung(pisah("a,b,c", ","), "-"))\n'
    '        ucap(huruf_besar(rapikan("  salam  ")))\n'
    '        ucap(ganti("halo dunia", "dunia", "THE ONES"))\n'
    '        ucap(potong("Assalamualaikum", 0, 5))\n'
    '        jika mengandung(d, 2) dan mengandung("tabayyun", "bay") maka:\n'
    '            ucap("mengandung ok")\n')
cek("daftar/teks v0.2 (tambah/pisah/gabung/potong/ganti/mengandung)",
    kode == 0 and "3" in keluar and "a-b-c" in keluar
    and "SALAM" in keluar and "halo THE ONES" in keluar
    and "Assal" in keluar and "mengandung ok" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

# impor + baca_berkas butuh berkas sungguhan di direktori yang sama
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "modul.ones").write_text(
        'bismillah\nniat: "modul uji"\nsurah Modul:\n'
        '    ayat ganda(n):\n        kembali n * 2\n'
        '    ayat utama:\n        ucap("utama modul tidak boleh jalan")\n',
        encoding="utf-8")
    (tmp / "data.txt").write_text("isi <berkas> luar", encoding="utf-8")
    (tmp / "utama.ones").write_text(
        'bismillah\nniat: "uji impor dan baca berkas"\nsurah Utama:\n'
        '    impor "modul.ones"\n'
        '    ayat pemeriksa(x):\n        kembali panjang(x) > 0\n'
        '    ayat utama:\n'
        '        ucap(ganda(21))\n'
        '        isi = baca_berkas("data.txt")\n'
        '        jika tabayyun(isi) maka:\n'
        '            ucap("SALAH: berkas luar harus haram")\n'
        '        selain:\n'
        '            tabayyun(isi, pemeriksa)\n'
        '            ucap(taubat(isi, "html"))\n',
        encoding="utf-8")
    kode, keluar, galat = jalankan_file(tmp / "utama.ones")
    cek("impor antar-surah + baca_berkas haram lalu tabayyun+taubat",
        kode == 0 and "42" in keluar and "isi &lt;berkas&gt; luar" in keluar
        and "utama modul tidak boleh jalan" not in keluar
        and "SALAH" not in keluar,
        f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji impor berputar"\nsurah Uji:\n'
    '    impor "tidak-ada.ones"\n'
    '    ayat utama:\n        ucap("hai")\n')
cek("impor berkas tidak ada ditolak",
    kode != 0 and "mengimpor" in galat,
    f"exit={kode} stderr={galat.strip()!r}")

print("== Fitur v0.3 ==")
kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji kamus dan untuk setiap"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        orang = {"nama": "Fatimah", "umur": 10}\n'
    '        orang["kota"] = "Jakarta"\n'
    '        ucap(orang["nama"] + " " + teks(panjang(orang)))\n'
    '        ucap(ada_kunci(orang, "kota"))\n'
    '        untuk setiap k dalam orang:\n'
    '            ucap(k)\n'
    '        total = 0\n'
    '        untuk setiap huruf dalam "salam":\n'
    '            total = total + 1\n'
    '        ucap(total)\n')
cek("kamus literal/indeks/tambah kunci + untuk setiap kamus/teks",
    kode == 0 and "Fatimah 3" in keluar and "benar" in keluar
    and "kota" in keluar and keluar.strip().endswith("5"),
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji pecahan eksak"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        ucap(1/8)\n'
    '        jika 1/3 + 1/6 == 1/2 maka:\n'
    '            ucap("eksak")\n'
    '        ucap(pecahan(2, 4))\n'
    '        ucap(pembilang(3/4))\n'
    '        ucap(penyebut(3/4))\n'
    '        ucap(desimal(1/8))\n'
    '        ucap(1 + 0)\n')
cek("pecahan eksak (1/8, 1/3+1/6=1/2, desimal) + regresi 1+0",
    kode == 0 and "1/8" in keluar and "eksak" in keluar
    and "1/2" in keluar and "0.125" in keluar
    and keluar.strip().endswith("1"),
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji tanggal"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        ucap(format_tanggal("2026-12-11"))\n'
    '        ucap(nama_hari("2026-12-11"))\n'
    '        ucap(panjang(hari_ini()))\n')
cek("tanggal: format_tanggal/nama_hari/hari_ini",
    kode == 0 and "11 Desember 2026" in keluar
    and "Jumat" in keluar and keluar.strip().endswith("10"),
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

# pustaka diimpor relatif terhadap program: tulis program uji di root repo
with tempfile.NamedTemporaryFile(
        "w", suffix=".ones", dir=ROOT, delete=False,
        encoding="utf-8") as f:
    f.write(
        'bismillah\nniat: "uji pustaka"\nsurah Uji:\n'
        '    impor "pustaka/matematika.ones"\n'
        '    impor "pustaka/teks.ones"\n'
        '    impor "pustaka/zakat.ones"\n'
        '    impor "pustaka/waris.ones"\n'
        '    impor "pustaka/muamalah.ones"\n'
        '    impor "pustaka/ibadah.ones"\n'
        '    ayat utama:\n'
        '        ucap(faktorial(6))\n'
        '        ucap(kpk(4, 6))\n'
        '        jika prima(17) dan tidak prima(18) maka:\n'
        '            ucap("prima ok")\n'
        '        ucap(balik_teks("salam"))\n'
        '        ucap(hitung_kata("assalamualaikum warahmatullah"))\n'
        '        ucap(zakat_mal(100000000, 1000000))\n'
        '        ucap(zakat_mal(1000000, 1000000))\n'
        '        b = hitung_waris(240, salah, benar, benar, benar, 0, 0)\n'
        '        ucap(b["suami"])\n'
        '        ucap(b["ibu"])\n'
        '        ucap(b["ayah"])\n'
        '        akad = akad_jual_beli("A", "B", "beras", 100, benar, benar)\n'
        '        ucap(akad_jelas(akad))\n'
        '        ucap(indikasi_riba_pinjaman(100, 110))\n'
        '        ucap(indikasi_riba_pinjaman(100, 100))\n'
        '        u = catat_utang("A", "B", 90, "2027-01-01")\n'
        '        u = tambah_saksi(u, "C")\n'
        '        u = bayar_utang(u, 40)\n'
        '        ucap(u["sisa"])\n'
        '        ucap(panjang(u["saksi"]))\n'
        '        ucap(timbangan_adil(5, 5))\n'
        '        ucap(total_rakaat_fardhu())\n'
        '        ucap(fidyah_puasa(2, 30000))\n'
        '        ucap(kafarat_sumpah_makan(1000))\n'
        '        ucap(kafarat_zhihar_makan(1000))\n'
        '        ucap(panjang(manasik_haji()))\n')
    path_pustaka = f.name
try:
    kode, keluar, galat = jalankan_file(path_pustaka)
finally:
    Path(path_pustaka).unlink(missing_ok=True)
cek("pustaka matematika/teks/zakat/waris/muamalah/ibadah",
    kode == 0 and "720" in keluar and "12" in keluar
    and "prima ok" in keluar and "malas" in keluar
    and "2500000" in keluar and "120" in keluar
    and "80" in keluar and "benar" in keluar
    and "salah" in keluar and "50" in keluar
    and "17" in keluar and "60000" in keluar
    and "10000" in keluar and keluar.strip().endswith("8"),
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji galat ramah"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        nama = "Fatimah"\n'
    '        ucap(namaa)\n')
cek("galat dwibahasa + petunjuk ejaan",
    kode != 0 and "Baris 6" in galat and "EN: Line 6" in galat
    and "Maksudmu 'nama'?" in galat,
    f"exit={kode} stderr={galat.strip()!r}")

kode, keluar, galat = jalankan_sumber(
    'bismillah\nniat: "uji kunci hilang"\nsurah Uji:\n'
    '    ayat utama:\n'
    '        orang = {"nama": "Fatimah"}\n'
    '        ucap(orang["namaa"])\n')
cek("galat kunci kamus + petunjuk kunci mirip",
    kode != 0 and "tidak ada di kamus" in galat
    and "Maksudmu kunci 'nama'?" in galat,
    f"exit={kode} stderr={galat.strip()!r}")

print("== Self-hosting: THE ONES menjalankan THE ONES ==")
# argumen() membuka jalan: argumen baris perintah, berstatus haram
with tempfile.NamedTemporaryFile(
        "w", suffix=".ones", dir=ROOT, delete=False,
        encoding="utf-8") as f:
    f.write(
        'bismillah\nniat: "uji argumen"\nsurah Uji:\n'
        '    ayat pemeriksa(x):\n        kembali panjang(teks(x)) > 0\n'
        '    ayat utama:\n'
        '        a = argumen()\n'
        '        tabayyun(a, pemeriksa)\n'
        '        ucap(panjang(taubat(a)))\n'
        '        jika tabayyun(a[0]) maka:\n'
        '            ucap("SALAH: argumen luar harus haram")\n'
        '        selain:\n'
        '            tabayyun(a[0], pemeriksa)\n'
        '            ucap(taubat(a[0]))\n')
    path_argumen = f.name
try:
    kode, keluar, galat = jalankan_dengan_argumen([path_argumen, "salam"])
finally:
    Path(path_argumen).unlink(missing_ok=True)
cek("argumen() daftar haram, taubat membersihkan",
    kode == 0 and keluar.splitlines()[:2] == ["1", "salam"]
    and "SALAH" not in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

SELFHOST = ROOT / "selfhost" / "theones.ones"
for nama_file in ["sapa.ones", "refrain.ones", "waris.ones",
                  "kamus.ones", "zakat.ones", "impor-utama.ones"]:
    kode_langsung, keluar_langsung, _ = jalankan_dengan_argumen(
        [ROOT / "examples" / nama_file])
    kode_self, keluar_self, galat_self = jalankan_dengan_argumen(
        [SELFHOST, f"examples/{nama_file}"], timeout=120)
    cek(f"self-host {nama_file} output sama persis",
        kode_self == 0 and normalisasi(keluar_self) == normalisasi(keluar_langsung),
        f"exit={kode_self} stdout={keluar_self!r} "
        f"stderr={galat_self.strip()!r}")

kode, keluar, galat = jalankan_dengan_argumen(
    [SELFHOST, "examples/amanah.ones"], timeout=120)
cek("self-host amanah.ones (taint/tawakkal/hisab)",
    kode == 0 and "Kiriman belum terverifikasi" in keluar
    and "Pesan aman:" in keluar and "Tertangkap tawakkal:" in keluar
    and "=== HISAB ===" in keluar,
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")

# Berlapis dua: bootstrap -> THE ONES -> THE ONES -> sapa.
# Lambat (belasan detik) tapi inilah bukti kemandiriannya.
kode_langsung, keluar_langsung, _ = jalankan_dengan_argumen(
    [ROOT / "examples" / "sapa.ones"])
kode, keluar, galat = jalankan_dengan_argumen(
    [SELFHOST, "selfhost/theones.ones", "examples/sapa.ones"],
    timeout=300)
cek("self-host berlapis dua menjalankan sapa.ones sama persis",
    kode == 0 and normalisasi(keluar) == normalisasi(keluar_langsung),
    f"exit={kode} stdout={keluar!r} stderr={galat.strip()!r}")


print("== Sistem komputing: compiler -> VM, scheduler adil ==")
# compiler subset .ones -> bytecode .tbc, lalu VM menjalankannya
for nama_mini, potongan in [
        ("waris-mini", ["Istri (1/8): Rp15000000",
                        "Ibu (1/6): Rp20000000",
                        "Anak laki-laki (sisa): Rp85000000",
                        "Timbangan lurus"]),
        ("refrain-mini", ["Nikmat ke-5",
                          "Fabiayyi ala'i rabbikuma tukadzdziban"])]:
    kode_c, bytecode, galat_c = jalankan_dengan_argumen(
        [ROOT / "sistem" / "compiler.ones",
         f"sistem/contoh/{nama_mini}.ones"])
    cek(f"compiler {nama_mini}.ones -> bytecode berniat",
        kode_c == 0 and bytecode.startswith("BISMILLAH\nNIAT ")
        and "HALT" in bytecode, galat_c.strip())
    with tempfile.NamedTemporaryFile(
            "w", suffix=".tbc", dir=ROOT / "sistem" / "contoh",
            delete=False, encoding="utf-8") as f:
        f.write(bytecode)
        path_tbc = f.name
    try:
        kode_v, keluar_v, galat_v = jalankan_dengan_argumen(
            [ROOT / "sistem" / "vm.ones",
             f"sistem/contoh/{Path(path_tbc).name}"])
    finally:
        Path(path_tbc).unlink(missing_ok=True)
    cek(f"VM menjalankan {nama_mini} hasil compiler",
        kode_v == 0 and all(p in keluar_v for p in potongan)
        and "GALAT VM" not in keluar_v,
        f"exit={kode_v} stdout={keluar_v!r} stderr={galat_v.strip()!r}")

kode, keluar, galat = jalankan_dengan_argumen(
    [ROOT / "sistem" / "vm.ones", "sistem/contoh/panggil.tbc"])
cek("VM CALL/RET + amanah + hisab (panggil.tbc)",
    kode == 0 and "15000000" in keluar
    and "bagian istri terhitung di VM" in keluar, galat.strip())

kode, keluar, galat = jalankan_dengan_argumen(
    [ROOT / "sistem" / "vm.ones", "sistem/contoh/haram-ditolak.tbc"])
cek("VM menolak aliran haram ke UCAP",
    kode == 0 and "GALAT VM: data haram ditolak UCAP" in keluar
    and "kiriman belum terverifikasi" not in keluar
    and "tidak boleh sampai sini" not in keluar, galat.strip())

with tempfile.NamedTemporaryFile(
        "w", suffix=".tbc", dir=ROOT / "sistem" / "contoh",
        delete=False, encoding="utf-8") as f:
    f.write("BISMILLAH\nPUSH 1\nUCAP\nHALT\n")
    path_tanpa_niat = f.name
try:
    kode, keluar, galat = jalankan_dengan_argumen(
        [ROOT / "sistem" / "vm.ones",
         f"sistem/contoh/{Path(path_tanpa_niat).name}"])
finally:
    Path(path_tanpa_niat).unlink(missing_ok=True)
cek("VM menolak bytecode tanpa NIAT",
    "tanpa NIAT ditolak" in keluar, f"stdout={keluar!r}")

with tempfile.NamedTemporaryFile(
        "w", suffix=".tbc", dir=ROOT / "sistem" / "contoh",
        delete=False, encoding="utf-8") as f:
    f.write("BISMILLAH\nNIAT uji amanah\nAMANAH harta\nPUSH 1\n"
            "STORE harta\nPUSH 2\nSTORE harta\nHALT\n")
    path_amanah = f.name
try:
    kode, keluar, galat = jalankan_dengan_argumen(
        [ROOT / "sistem" / "vm.ones",
         f"sistem/contoh/{Path(path_amanah).name}"])
finally:
    Path(path_amanah).unlink(missing_ok=True)
cek("VM STORE menolak menimpa amanah",
    "tidak boleh ditimpa" in keluar, f"stdout={keluar!r}")

kode, keluar, galat = jalankan_dengan_argumen(
    [ROOT / "sistem" / "jadwal.ones"])
cek("scheduler adil Jain=1 lawan serakah 0.653",
    kode == 0 and "Indeks Jain (layanan/bobot pada t=18): 1" in keluar
    and "0.6533333333333333" in keluar
    and "Timbangan lurus" in keluar, galat.strip())

print("== Tes properti (invarian acak ber-seed) ==")
hasil_properti = subprocess.run(
    [sys.executable, str(ROOT / "tests" / "test_properti.py")],
    capture_output=True, text=True, timeout=120)
for baris in hasil_properti.stdout.splitlines():
    print("  " + baris)
cek("tes properti: semua invarian bertahan",
    hasil_properti.returncode == 0,
    hasil_properti.stderr.strip()[-500:])

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
