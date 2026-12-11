#!/usr/bin/env python3
"""Fuzzing THE ONES — program rusak & program acak harus selalu anggun.

Seeded (deterministik): ribuan sumber dari empat kategori —

  A. sup token acak (malformed total),
  B. mutasi program benih yang sah,
  C. program "valid-ish" hasil generator (sintaks sah, semantik kacau:
     tipe salah, indeks liar, bagi nol, inf/nan, aritas salah, ...),
  D. korpus tepi terarah (bersarang sangat dalam, struktur berputar,
     literal raksasa, penggandaan eksponensial, jalur NUL, UTF-8 rusak,
     URL rusak, berhenti/kembali liar, ulangi bersarang untuk analisis).

Setiap sumber dimasukkan ke tiga API in-process:
  - theones.jalankan_sumber  (lexer + parser + interpreter)
  - alat/analisis.analisis_sumber  (tidak boleh melempar apa pun)
  - alat/tafsir.jelaskan

Invarian: tidak pernah traceback Python (pengecualian selain
GalatTheOnes), tidak pernah hang (timeout per panggilan via SIGALRM +
THEONES_BATAS_LANGKAH/REKURSI kecil). Berhasil jalan pun boleh —
yang dilarang hanya crash/hang.

Jalankan:  python3 tests/test_fuzz.py
"""

import io
import os
import random
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "alat"))

TMP = Path(tempfile.mkdtemp(prefix="theones-fuzz-"))
# Batas kecil supaya loop liar berhenti cepat; log hisab di tmp dan
# dikosongkan berkala (Interpreter membaca ekor log tiap dibuat).
os.environ["THEONES_BATAS_LANGKAH"] = "600"
os.environ["THEONES_BATAS_REKURSI"] = "48"
os.environ["THEONES_HISAB_LOG"] = str(TMP / "hisab.log")
os.environ.pop("THEONES_HISAB_KEY", None)
os.environ.pop("THEONES_HISAB_KEY_FILE", None)

import analisis  # noqa: E402
import tafsir  # noqa: E402
import theones  # noqa: E402

# Berkas pendukung untuk impor/baca_berkas hasil generator.
(TMP / "kosong.ones").write_text(
    'bismillah\nniat: "modul kosong"\n\nsurah Kosong:\n'
    "    ayat sapa:\n        kembali \"salam\"\n", encoding="utf-8")
(TMP / "rusak.ones").write_bytes(
    b'bismillah\nniat: "x"\nsurah A:\n    ayat utama:\n'
    b'        ucap("\xff")\n')
(TMP / "data.txt").write_bytes(b"\xff\xfe data rusak")

# masukan() tidak pernah boleh membaca terminal tes.
sys.stdin = io.StringIO("")


class _Buang(io.TextIOBase):
    """Sink stdout: buang keluaran program fuzz (bisa besar)."""

    def write(self, teks):
        return len(teks)


class _TimeoutFuzz(Exception):
    pass


def _penangan_timeout(signum, frame):
    raise _TimeoutFuzz()


signal.signal(signal.SIGALRM, _penangan_timeout)

lolos = 0
gagal = 0
kegagalan = []          # (kategori, api, galat, cuplikan sumber)
hitung = {"sumber": 0, "panggilan": 0, "galat_anggun": 0, "sukses": 0}


def cek(nama, kondisi, detail=""):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}  {detail}")


def uji_sumber(kategori, sumber):
    """Masukkan satu sumber ke tiga API; catat crash/hang."""
    hitung["sumber"] += 1
    if hitung["sumber"] % 250 == 0:
        (TMP / "hisab.log").write_text("", encoding="utf-8")
    panggilan = [
        ("jalankan", lambda: theones.jalankan_sumber(
            sumber, direktori=str(TMP))),
        ("analisis", lambda: analisis.analisis_sumber(sumber)),
        ("tafsir", lambda: tafsir.jelaskan(sumber)),
    ]
    for nama_api, fn in panggilan:
        hitung["panggilan"] += 1
        signal.setitimer(signal.ITIMER_REAL, 3.0)
        try:
            lama = sys.stdout
            sys.stdout = _Buang()
            try:
                hasil = fn()
            finally:
                sys.stdout = lama
            if nama_api == "analisis" and not isinstance(hasil, list):
                raise AssertionError("analisis_sumber bukan list")
            if nama_api == "tafsir" and not isinstance(hasil, str):
                raise AssertionError("jelaskan bukan str")
            hitung["sukses"] += 1
        except theones.GalatTheOnes:
            if nama_api == "analisis":
                # Kontrak analisis_sumber: kembalikan temuan, jangan
                # melempar — main()/LSP tidak menangkap Galat di sini.
                _catat(kategori, nama_api,
                       "GalatTheOnes lolos dari analisis_sumber",
                       sumber)
            else:
                hitung["galat_anggun"] += 1
        except _TimeoutFuzz:
            _catat(kategori, nama_api, "TIMEOUT (hang > 3 detik)",
                   sumber)
        except Exception as galat:  # traceback Python = kegagalan
            _catat(kategori, nama_api,
                   f"{type(galat).__name__}: {galat}", sumber)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)


def _catat(kategori, api, galat, sumber):
    if len(kegagalan) < 20:
        kegagalan.append((kategori, api, galat, sumber[:400]))


def jalankan_kategori(nama, sumber_list):
    sebelum = len(kegagalan)
    mulai = time.monotonic()
    for sumber in sumber_list:
        uji_sumber(nama, sumber)
    durasi = time.monotonic() - mulai
    cek(f"fuzz {nama}: {len(sumber_list)} sumber x 3 API "
        f"tanpa crash/hang ({durasi:.1f}s)",
        len(kegagalan) == sebelum,
        "; ".join(f"[{k}/{a}] {g}" for k, a, g, _ in
                  kegagalan[sebelum:sebelum + 3]))


rng = random.Random(20261211)

# ---------------------------------------------------------------------------
# A. Sup token acak
# ---------------------------------------------------------------------------
TOKEN = [
    "bismillah", "niat", "surah", "ayat", "utama", "jika", "maka",
    "selain", "ulangi", "kali", "selama", "dalam", "untuk", "setiap",
    "amanah", "kembali", "tawakkal", "jika_gagal", "berhenti",
    "lanjut", "benar", "salah", "dan", "atau", "tidak", "halal",
    "tafsir", "impor", "kelas", "medan", "ucap", "panjang", "haram",
    "taubat", "tabayyun", "hisab", "catat", "x", "y", "nama",
    "0", "1", "42", "3.14", "999999999999999999999999",
    '"teks"', "'salam'", '"belum tertutup', "'putus",
    '"\\ud800"', '"\\x00\\xff"', '"🌙 بِسْمِ"',
    "+", "-", "*", "/", "//", "%", "==", "!=", "<", "<=", ">", ">=",
    "=", "(", ")", "[", "]", "{", "}", ",", ":", ".",
    "# komentar", "@", "$", "\\", "?", "!", "~", "^", "&", "|",
    "\x00", "é", "ٱقْرَأْ", "9" * 60,
]
KEPALA = 'bismillah\nniat: "fuzz"\n\nsurah Uji:\n    ayat utama:\n'


def sup_token():
    baris = []
    if rng.random() < 0.55:
        baris.append(KEPALA.rstrip("\n"))
    for _ in range(rng.randint(1, 14)):
        indent = rng.choice(["", " ", "  ", "    ", "        ",
                             "\t", "            "])
        isi = " ".join(rng.choice(TOKEN)
                       for _ in range(rng.randint(0, 9)))
        baris.append(indent + isi)
    sumber = "\n".join(baris)
    if rng.random() < 0.8:
        sumber += "\n"
    return sumber


# ---------------------------------------------------------------------------
# B. Mutasi program benih
# ---------------------------------------------------------------------------
BENIH = [
    KEPALA + '        amanah nama = "Miftah"\n'
    '        jika tabayyun(nama) maka:\n'
    '            ucap("Assalamualaikum, " + nama)\n'
    '        selain:\n            ucap("Assalamualaikum")\n'
    '        hisab.catat("selesai")\n',
    KEPALA + "        total = 0\n"
    "        ulangi 10 kali:\n            total = total + 1\n"
    '        untuk setiap i dalam [1, 2, 3]:\n'
    "            total = total + i\n"
    "        ucap(total, total / 3, pecahan(1, 8))\n",
    'bismillah\nniat: "kelas"\n\nsurah Uji:\n'
    "    kelas Dompet:\n        amanah medan isi\n"
    "        medan catatan\n"
    "        ayat tampil(self):\n"
    "            kembali teks(self.isi)\n"
    "    ayat utama:\n"
    '        d = Dompet(5000, "zakat")\n'
    "        ucap(d.tampil(), d.isi)\n",
    KEPALA + '        data = haram("kiriman")\n'
    "        tawakkal:\n            ucap(data)\n"
    "        jika_gagal e:\n            ucap(e)\n"
    "        kamus = {\"a\": [1, 2], \"b\": {\"c\": benar}}\n"
    '        ucap(kamus["a"][1], kunci(kamus), panjang(kamus))\n',
    'bismillah\nniat: "rekursi"\n\nsurah Uji:\n'
    "    ayat faktorial(n):\n"
    "        jika n <= 1 maka:\n            kembali 1\n"
    "        kembali n * faktorial(n - 1)\n"
    "    ayat utama:\n        ucap(faktorial(10))\n",
    KEPALA + '        teks1 = "satu dua tiga"\n'
    '        bagian = pisah(teks1, " ")\n'
    '        ucap(gabung(bagian, "-"), huruf_besar(teks1), '
    'potong(teks1, 0, 4))\n'
    "        x = [3, 1, 2]\n        x[0] = 9\n"
    "        ucap(x, mengandung(x, 9), ada_kunci({\"k\": 1}, \"k\"))\n",
]


def mutasi():
    sumber = rng.choice(BENIH)
    for _ in range(rng.randint(1, 4)):
        jenis = rng.randrange(8)
        baris = sumber.splitlines(keepends=True)
        if jenis == 0 and sumber:            # hapus potongan karakter
            i = rng.randrange(len(sumber))
            sumber = sumber[:i] + sumber[i + rng.randint(1, 12):]
        elif jenis == 1:                     # sisip token
            i = rng.randrange(len(sumber) + 1)
            sumber = (sumber[:i] + " " + rng.choice(TOKEN) + " "
                      + sumber[i:])
        elif jenis == 2 and baris:           # hapus baris
            baris.pop(rng.randrange(len(baris)))
            sumber = "".join(baris)
        elif jenis == 3 and baris:           # duplikat baris
            i = rng.randrange(len(baris))
            baris.insert(i, baris[i])
            sumber = "".join(baris)
        elif jenis == 4 and len(baris) > 1:  # tukar baris
            i, j = rng.randrange(len(baris)), rng.randrange(len(baris))
            baris[i], baris[j] = baris[j], baris[i]
            sumber = "".join(baris)
        elif jenis == 5:                     # potong ekor
            sumber = sumber[:rng.randrange(len(sumber) + 1)]
        elif jenis == 6 and baris:           # acak indentasi
            i = rng.randrange(len(baris))
            baris[i] = rng.choice(["", " ", "   ", "        ",
                                   "\t\t"]) + baris[i].lstrip()
            sumber = "".join(baris)
        elif jenis == 7:                     # sisip kurung/kutip
            i = rng.randrange(len(sumber) + 1)
            sumber = (sumber[:i]
                      + rng.choice('()[]{}"\':,=+-*/')
                      + sumber[i:])
    return sumber


# ---------------------------------------------------------------------------
# C. Program valid-ish (sintaks sah, semantik kacau)
# ---------------------------------------------------------------------------
VARIABEL = ["a", "b", "c", "x", "y", "total", "data", "daftar1",
            "kamus1", "tidak_ada", "utama", "ucap"]
BUILTIN_AMAN = [
    "ucap", "panjang", "teks", "angka", "haram", "tabayyun",
    "taubat", "tambah", "potong", "pisah", "gabung", "huruf_besar",
    "huruf_kecil", "rapikan", "ganti", "mengandung", "kunci",
    "ada_kunci", "pecahan", "pembilang", "penyebut", "desimal",
    "hari_ini", "nama_hari", "format_tanggal", "argumen", "halal",
]
TEKS_LITERAL = [
    '"salam"', '"a b c"', '""', '"2026-12-11"', '"2026-13-45"',
    '"inf"', '"nan"', '"1e9999"', '"bukan angka"', '"\\ud800"',
    '"a\\x00b"', '"🌙"', '"sql"', '"html"', '"shell"',
    '"kosong.ones"', '"rusak.ones"', '"data.txt"',
    '"tidak-ada.ones"', '"../keluar.txt"', '"a\\x00b"',
    '"https://[::1"', '"ftp://contoh.id/"', '"https://contoh.id:99999/"',
]


def ekspresi(kedalaman=0):
    if kedalaman > 3 or rng.random() < 0.35:
        return rng.choice([
            str(rng.randint(-100, 100)),
            str(rng.randint(0, 10 ** rng.randint(1, 30))),
            rng.choice(["0", "1", "2.5", "0.0", "benar", "salah"]),
            rng.choice(TEKS_LITERAL),
            rng.choice(VARIABEL),
        ])
    jenis = rng.randrange(9)
    e = lambda: ekspresi(kedalaman + 1)  # noqa: E731
    if jenis == 0:
        return f"({e()} {rng.choice(['+', '-', '*', '/', '//', '%'])} {e()})"
    if jenis == 1:
        return (f"({e()} {rng.choice(['==', '!=', '<', '<=', '>', '>='])}"
                f" {e()})")
    if jenis == 2:
        return f"({e()} {rng.choice(['dan', 'atau'])} {e()})"
    if jenis == 3:
        return f"{rng.choice(['tidak ', '-'])}({e()})"
    if jenis == 4:
        isi = ", ".join(e() for _ in range(rng.randint(0, 4)))
        return f"[{isi}]"
    if jenis == 5:
        isi = ", ".join(f"{e()}: {e()}"
                        for _ in range(rng.randint(0, 3)))
        return "{" + isi + "}"
    if jenis == 6:
        nama = rng.choice(BUILTIN_AMAN + ["bantu", "faktorial",
                                          "Dompet", "tidak_ada"])
        arg = ", ".join(e() for _ in range(rng.randint(0, 3)))
        return f"{nama}({arg})"
    if jenis == 7:
        return f"{e()}[{e()}]"
    return f"{e()}.{rng.choice(['isi', 'catat', 'verifikasi', 'xyz', 'tampil'])}"


def pernyataan(tingkat, kedalaman=0):
    """Daftar baris pernyataan berindentasi `tingkat` (satuan 4 spasi)."""
    pad = "    " * tingkat
    jenis = rng.randrange(12 if kedalaman < 2 else 7)
    if jenis == 0:
        return [f"{pad}{rng.choice(VARIABEL)} = {ekspresi()}"]
    if jenis == 1:
        return [f"{pad}amanah {rng.choice(['a', 'b', 'titipan'])}"
                f"{rng.choice(['', ': halal'])} = {ekspresi()}"]
    if jenis == 2:
        return [f"{pad}ucap({ekspresi()})"]
    if jenis == 3:
        return [f"{pad}{ekspresi()}"]
    if jenis == 4:
        return [f"{pad}{rng.choice(VARIABEL)}[{ekspresi()}]"
                f" = {ekspresi()}"]
    if jenis == 5:
        return [f"{pad}{rng.choice(VARIABEL)}."
                f"{rng.choice(['isi', 'catatan', 'xyz'])}"
                f" = {ekspresi()}"]
    if jenis == 6:
        return [f"{pad}{rng.choice(['kembali ' + ekspresi(), 'kembali', 'berhenti', 'lanjut'])}"]
    if jenis == 7:
        baris = [f"{pad}jika {ekspresi()} maka:"]
        baris += pernyataan(tingkat + 1, kedalaman + 1)
        if rng.random() < 0.5:
            baris.append(f"{pad}selain:")
            baris += pernyataan(tingkat + 1, kedalaman + 1)
        return baris
    if jenis == 8:
        jumlah = rng.choice(["0", "1", "3", "-2", "999999",
                             'angka("inf")', 'angka("nan")',
                             '"teks"', "1/2", "benar"])
        baris = [f"{pad}ulangi {jumlah} kali:"]
        baris += pernyataan(tingkat + 1, kedalaman + 1)
        return baris
    if jenis == 9:
        baris = [f"{pad}untuk setiap item dalam {ekspresi()}:"]
        baris += pernyataan(tingkat + 1, kedalaman + 1)
        return baris
    if jenis == 10:
        baris = [f"{pad}tawakkal:"]
        baris += pernyataan(tingkat + 1, kedalaman + 1)
        baris.append(f"{pad}jika_gagal e:")
        baris += pernyataan(tingkat + 1, kedalaman + 1)
        return baris
    # jenis 11: efek samping terbatas di tmp / URL rusak pra-jaringan
    return [rng.choice([
        f'{pad}impor "{rng.choice(["kosong.ones", "rusak.ones", "tidak-ada.ones"])}"',
        f"{pad}x = baca_berkas({rng.choice(TEKS_LITERAL)})",
        f'{pad}tulis_berkas("keluar.txt", {ekspresi()})',
        f"{pad}ucap(ambil_url({rng.choice(TEKS_LITERAL)}))",
        f"{pad}hisab.catat({ekspresi()})",
        f"{pad}ucap(hisab.verifikasi())",
    ])]


def program_valid_ish():
    baris = ["bismillah", 'niat: "fuzz valid-ish"', "", "surah Uji:"]
    if rng.random() < 0.25:
        baris += [
            "    kelas Dompet:",
            "        amanah medan isi",
            "        medan catatan",
            "        ayat tampil(self):",
            "            kembali teks(self.isi)",
        ]
    if rng.random() < 0.6:
        baris.append("    ayat bantu(p):")
        for _ in range(rng.randint(1, 3)):
            baris += pernyataan(2)
        baris.append("        kembali p")
    if rng.random() < 0.3:
        baris += [
            "    ayat faktorial(n):",
            "        jika n <= 1 maka:",
            "            kembali 1",
            "        kembali n * faktorial(n - 1)",
        ]
    baris.append("    ayat utama:")
    for _ in range(rng.randint(1, 6)):
        baris += pernyataan(2)
    return "\n".join(baris) + "\n"


# ---------------------------------------------------------------------------
# D. Korpus tepi terarah
# ---------------------------------------------------------------------------
def prog(badan):
    baris = "\n".join("        " + b for b in badan.splitlines())
    return KEPALA + baris + "\n"


def korpus_tepi():
    kasus = [
        "", "bismillah\n", "bismillah", "\x00\x01\x02", "🌙" * 500,
        prog("ucap(" + "(" * 3000 + "1" + ")" * 3000 + ")"),
        prog("ucap(" + "tidak " * 3000 + "benar)"),
        prog("ucap(" + "-" * 3000 + "1)"),
        prog("ucap(" + "[" * 2000 + "1" + "]" * 2000 + ")"),
        prog("ucap(" + "+".join(["1"] * 5000) + ")"),
        prog("ucap(" + "9" * 5000 + ")"),
        prog("ucap(" + "9" * 5000 + ".5)"),
        prog("x = 99999999999999999999\n" + "x = x * x\n" * 12
             + "ucap(x)"),
        prog("x = [1]\nx[0] = x\nucap(x)"),
        prog("x = [1]\nx[0] = x\namanah y = x\nucap(y)"),
        prog("x = [1]\nx[0] = x\ny = taubat(x)\nucap(y)"),
        prog('x = {"a": 1}\nx["b"] = x\nucap(x)\namanah y = x\nucap(y)'),
        prog('x = [1, 2]\nucap(x[angka("inf")])'),
        prog('x = [1, 2]\nucap(x[angka("nan")])'),
        prog('ulangi angka("inf") kali:\n    ucap(1)'),
        prog('ulangi angka("nan") kali:\n    ucap(1)'),
        prog('ucap(potong("abc", angka("inf")))'),
        prog('x = [1]\nx[angka("nan")] = 2'),
        prog('x = {"a": 1}\nucap(x[[1]])'),
        prog('x = {"a": 1}\nucap(ada_kunci(x, [1]), mengandung(x, {"b": 2}))'),
        prog('tulis_berkas("a\\x00b", "x")'),
        prog('ucap(baca_berkas("a\\x00b"))'),
        prog('impor "a\\x00b.ones"'),
        prog('impor "rusak.ones"'),
        prog('x = baca_berkas("data.txt")\nucap(1)'),
        prog('ucap(ambil_url("https://[::1"))'),
        prog('ucap(ambil_url("https://\\ud800.id/"))'),
        prog("berhenti"), prog("lanjut"), prog("kembali 5\nucap(1)"),
        'bismillah\nniat: "x"\nsurah A:\n    kembali 5\n'
        "    ayat utama:\n        ucap(1)\n",
        'bismillah\nniat: "x"\nsurah A:\n    ayat keluar:\n'
        "        berhenti\n    ayat utama:\n"
        "        ulangi 3 kali:\n            keluar()\n"
        '            ucap("putaran")\n        ucap("selesai")\n',
        prog('hisab.catat("\\ud800")'),
        prog('tulis_berkas("a.txt", "\\ud800")'),
        prog('ucap("\\ud800")'),
        # Penggandaan eksponensial: harus berhenti oleh batas ukuran.
        prog('x = "aaaaaaaaaa"\nulangi 40 kali:\n    x = x + x\n'
             "ucap(panjang(x))"),
        prog("x = [1]\nulangi 40 kali:\n    x = x + x\n"
             "ucap(panjang(x))"),
        prog("x = 999999999\nulangi 40 kali:\n    x = x * x\nucap(1)"),
        prog("x = 1/99999999999999999999\nulangi 40 kali:\n"
             "    x = x * x\nucap(x)"),
        prog('x = "aaaaaaaaaaaaaaaaaaaa"\nulangi 25 kali:\n'
             '    x = ganti(x, "a", x)\nucap(panjang(x))'),
        prog('x = ["aaaaaaaaaa"]\nulangi 30 kali:\n'
             "    x = x + x\nucap(gabung(x))"),
        prog("x = 99999999999999999999\n" + "x = x * x\n" * 8
             + "ucap(desimal(x))"),
        prog("x = 99999999999999999999\n" + "x = x * x\n" * 8
             + "ucap(angka(x))"),
        prog('ucap(angka([1]), angka("1e9999"), pecahan(1, 0))'),
        prog("ucap(1.0 / 0.0)"), prog("ucap(1.5 % 0.0)"),
        prog('x = {"a": 1}\nuntuk setiap k dalam x:\n'
             '    x["b"] = 2\n    ucap(k)'),
        'bismillah\nniat: "x"\nsurah A:\n    kelas Node:\n'
        "        medan berikut\n    ayat utama:\n"
        "        n = Node(1)\n        n.berikut = n\n"
        "        ucap(n)\n        amanah m = n\n        ucap(m)\n",
    ]
    # Blok bersarang sangat dalam.
    baris = ['bismillah', 'niat: "x"', "surah A:", "    ayat utama:"]
    for i in range(400):
        baris.append("        " + "    " * i + "jika benar maka:")
    baris.append("        " + "    " * 400 + "ucap(1)")
    kasus.append("\n".join(baris) + "\n")
    # Ulangi bersarang: analisis tidak boleh eksponensial.
    baris = ['bismillah', 'niat: "x"', "surah A:", "    ayat utama:"]
    for i in range(25):
        baris.append("        " + "    " * i + "ulangi 2 kali:")
    baris.append("        " + "    " * 25 + "ucap(haram(1))")
    kasus.append("\n".join(baris) + "\n")
    return kasus


def main():
    mulai = time.monotonic()
    print("== Fuzz THE ONES (seed 20261211) ==")
    jalankan_kategori("sup-token", [sup_token() for _ in range(1500)])
    jalankan_kategori("mutasi-benih", [mutasi() for _ in range(2000)])
    jalankan_kategori("valid-ish",
                      [program_valid_ish() for _ in range(2000)])
    jalankan_kategori("korpus-tepi", korpus_tepi())

    # Spot-check CLI: traceback tidak boleh muncul di stderr.
    print("== Spot-check CLI ==")
    lingkungan = dict(os.environ)
    for nama, sumber in [
            ("kurung-dalam", prog("ucap(" + "(" * 3000 + "1"
                                  + ")" * 3000 + ")")),
            ("angka-raksasa", prog("ucap(" + "9" * 5000 + ")")),
            ("surrogate", prog('ucap("\\ud800")')),
            ("berputar", prog("x = [1]\nx[0] = x\nucap(x)")),
            ("berhenti-liar", prog("berhenti"))]:
        jalur = TMP / f"cli-{nama}.ones"
        jalur.write_text(sumber, encoding="utf-8")
        try:
            hasil = subprocess.run(
                [sys.executable, str(ROOT / "theones.py"), str(jalur)],
                capture_output=True, text=True, timeout=20,
                env=lingkungan, cwd=TMP)
            cek(f"CLI {nama}: tanpa traceback",
                "Traceback" not in hasil.stderr
                and hasil.returncode in (0, 1),
                hasil.stderr[:300])
        except subprocess.TimeoutExpired:
            cek(f"CLI {nama}: tanpa traceback", False, "TIMEOUT")

    durasi = time.monotonic() - mulai
    print(f"\nTotal: {hitung['sumber']} sumber, "
          f"{hitung['panggilan']} panggilan API "
          f"({hitung['sukses']} sukses, "
          f"{hitung['galat_anggun']} galat anggun), "
          f"{durasi:.1f} detik")
    if kegagalan:
        print("\nContoh kegagalan:")
        for kategori, api, galat, cuplikan in kegagalan[:5]:
            print(f"  [{kategori}/{api}] {galat}\n"
                  f"    sumber: {cuplikan!r}")
    print(f"Hasil: {lolos} lolos, {gagal} gagal")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
