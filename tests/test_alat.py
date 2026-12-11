#!/usr/bin/env python3
"""Tes perkakas THE ONES: repl.py, alat/format.py, alat/analisis.py,
dan ekstensi editor/vscode/.

Jalankan dari root repo:  python3 tests/test_alat.py
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "alat"))

from theones import Parser, lex  # noqa: E402
import analisis  # noqa: E402
import format as formatter  # noqa: E402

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


def jalankan(args, masukan=None):
    hasil = subprocess.run(
        [sys.executable] + [str(a) for a in args],
        input=masukan, capture_output=True, text=True, timeout=30,
        cwd=ROOT)
    return hasil.returncode, hasil.stdout, hasil.stderr


# ---------------------------------------------------------------------------
print("== REPL (sesi lewat pipe) ==")
sesi = "\n".join([
    'amanah nama = "Miftah"',
    'ucap("Assalamualaikum, " + nama)',
    "1/8 + 1/8",
    'nama = "diubah"',          # amanah: galat, sesi harus tetap hidup
    "x = 40",
    "x + 2",                    # variabel persisten antarbaris
    "jika x > 10 maka:",
    '    ucap("besar")',
    "selain:",
    '    ucap("kecil")',
    "",                         # baris kosong menjalankan blok
    "ayat sapa(siapa):",
    '    kembali "Halo, " + siapa',
    "",
    "sapa(nama)",
    'ucap(haram("kotor"))',     # galat haram, sesi tetap hidup
    "ulangi 2 kali:",
    '    ucap("ulangi")',
    "",
    'hisab.catat("sesi uji alat")',
    ":bantuan",
    ":keluar",
]) + "\n"
kode, keluar, galat = jalankan([ROOT / "repl.py", "--niat", "menguji REPL"],
                               masukan=sesi)
cek("REPL exit 0", kode == 0, galat)
cek("REPL banner + niat", "THE ONES" in keluar and "menguji REPL" in keluar)
cek("REPL ucap + amanah persisten", "Assalamualaikum, Miftah" in keluar)
cek("REPL ekspresi pecahan eksak", "\n>>> 1/4" in keluar, keluar)
cek("REPL galat amanah tidak mematikan sesi",
    "adalah amanah dan tidak boleh diubah" in keluar and "42" in keluar)
cek("REPL blok jika/selain multi-baris", "besar" in keluar)
cek("REPL ayat didefinisikan lalu dipanggil", "Halo, Miftah" in keluar)
cek("REPL galat haram ditampilkan",
    "Data haram tidak boleh diucapkan" in keluar)
cek("REPL blok ulangi", keluar.count("ulangi\n") >= 2, keluar)
cek("REPL :bantuan", ":keluar" in keluar and "Perintah sesi" in keluar)
cek("REPL hisab dicetak saat keluar",
    "=== HISAB ===" in keluar and "1. sesi uji alat" in keluar)

kode, keluar, galat = jalankan([ROOT / "repl.py"], masukan="2 + 3\n")
cek("REPL pipe tanpa --niat memakai niat bawaan + EOF bersih",
    kode == 0 and "5" in keluar and "=== HISAB ===" in keluar, galat)

# ---------------------------------------------------------------------------
print("== Formatter ==")


def ast_tanpa_baris(node):
    if isinstance(node, tuple):
        node = tuple(ast_tanpa_baris(e) for e in node)
        if len(node) > 1 and isinstance(node[0], str) and \
                isinstance(node[1], int):
            node = (node[0], 0) + node[2:]
        return node
    if isinstance(node, list):
        return [ast_tanpa_baris(e) for e in node]
    return node


contoh = sorted((ROOT / "examples").glob("*.ones"))
cek("ada berkas contoh", len(contoh) >= 10)
for berkas in contoh:
    sumber = berkas.read_text(encoding="utf-8")
    rapi = formatter.format_sumber(sumber)
    cek(f"format idempoten: {berkas.name}",
        formatter.format_sumber(rapi) == rapi)
    cek(f"format tidak mengubah AST: {berkas.name}",
        ast_tanpa_baris(Parser(lex(sumber)).parse_program()) ==
        ast_tanpa_baris(Parser(lex(rapi)).parse_program()))

# Semantik terjaga saat dijalankan (contoh mandiri tanpa impor).
for nama in ("sapa.ones", "amanah.ones", "refrain.ones", "belajar-01.ones"):
    sumber = (ROOT / "examples" / nama).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        asli = Path(tmp) / "asli.ones"
        rapi_berkas = Path(tmp) / "rapi.ones"
        asli.write_text(sumber, encoding="utf-8")
        rapi_berkas.write_text(formatter.format_sumber(sumber),
                               encoding="utf-8")
        hasil_asli = jalankan([ROOT / "theones.py", asli])
        hasil_rapi = jalankan([ROOT / "theones.py", rapi_berkas])
    def normal(hasil):
        kode, keluar, galat = hasil
        return kode, re.sub(r" \[[^\]]*#[0-9a-f]{12}\]", "",
                            keluar), galat
    cek(f"format menjaga keluaran program: {nama}",
        normal(hasil_asli) == normal(hasil_rapi),
        f"{hasil_asli} != {hasil_rapi}")

berantakan = (
    "bismillah   \n"
    'niat: "uji format"\n'
    "\n\n\n"
    "surah Uji:\n"
    "\tayat utama:\n"
    "      x = [1,\n"
    "           2, 3]   \n"
    '      jika x[0] == 1 maka:   \n'
    '            ucap("satu: # bukan komentar")\n'
    "      selain:\n"
    '            ucap("lain")\n'
    '      kamus = {"a": 1,\n'
    '               "b": 2}\n'
    '      ucap(kamus["b"])\n'
)
rapi = formatter.format_sumber(berantakan)
cek("format merapikan tab/indentasi/spasi akhir/baris kosong",
    "\t" not in rapi and "   \n" not in rapi and "\n\n\n" not in rapi
    and rapi.endswith("\n") and not rapi.endswith("\n\n"), repr(rapi))
cek("format idempoten pada sumber berantakan",
    formatter.format_sumber(rapi) == rapi)
cek("format menjaga string berisi ':' dan '#'",
    'ucap("satu: # bukan komentar")' in rapi)
cek("format AST sumber berantakan sama",
    ast_tanpa_baris(Parser(lex(berantakan)).parse_program()) ==
    ast_tanpa_baris(Parser(lex(rapi)).parse_program()))

with tempfile.TemporaryDirectory() as tmp:
    berkas = Path(tmp) / "uji.ones"
    berkas.write_text(berantakan, encoding="utf-8")
    kode, _, _ = jalankan([ROOT / "alat" / "format.py", berkas, "--cek"])
    cek("format --cek exit 1 saat belum rapi", kode == 1)
    kode, _, _ = jalankan([ROOT / "alat" / "format.py", berkas, "--tulis"])
    cek("format --tulis exit 0", kode == 0)
    kode, _, _ = jalankan([ROOT / "alat" / "format.py", berkas, "--cek"])
    cek("format --cek exit 0 sesudah --tulis", kode == 0)
    kode, keluar, _ = jalankan([ROOT / "theones.py", berkas])
    cek("hasil format bisa dijalankan",
        kode == 0 and "satu: # bukan komentar" in keluar, keluar)

# ---------------------------------------------------------------------------
print("== Analisis statis ==")

bersih = """\
bismillah
niat: "program bersih"

surah Bersih:
    ayat pemeriksa(x):
        kembali panjang(teks(x)) > 0
    ayat utama:
        kiriman = masukan("Nama? ")
        jika tabayyun(kiriman) maka:
            ucap(kiriman)
        tabayyun(kiriman, pemeriksa)
        bersih = taubat(kiriman, "html")
        amanah pesan: halal = bersih
        ucap("Pesan aman: " + pesan)
        hisab.catat("selesai")
"""
cek("analisis: program bersih lolos",
    analisis.analisis_sumber(bersih) == [],
    str(analisis.analisis_sumber(bersih)))

buruk = """\
surah Buruk:
    ayat utama:
        amanah tetap = 1
        tetap = 2
        data = baca_berkas("data.txt")
        ucap(data)
        tabayyun(data)
        ucap(data)
        amanah rahasia: halal = argumen()[0]
        hisab.catat(haram("kotor"))
"""
temuan = analisis.analisis_sumber(buruk, "buruk.ones")
kode_temuan = {(t.baris, t.kode) for t in temuan}
cek("analisis: tanpa bismillah+niat terdeteksi",
    (1, "pembuka") in kode_temuan and len(
        [t for t in temuan if t.kode == "pembuka"]) == 2, str(temuan))
cek("analisis: amanah diubah terdeteksi", (4, "amanah") in kode_temuan)
cek("analisis: baca_berkas -> ucap terdeteksi", (6, "haram") in kode_temuan)
cek("analisis: tabayyun tidak membersihkan", (8, "haram") in kode_temuan)
cek("analisis: argumen -> amanah halal terdeteksi",
    (9, "haram") in kode_temuan)
cek("analisis: haram -> hisab.catat terdeteksi",
    (10, "haram") in kode_temuan)

# Aliran lewat ayat: parameter menerima status argumen pemanggil.
lewat_ayat = """\
bismillah
niat: "aliran lewat ayat"

surah Lewat:
    ayat sampaikan(pesan):
        ucap(pesan)
    ayat utama:
        sampaikan(masukan())
"""
temuan = analisis.analisis_sumber(lewat_ayat)
cek("analisis: haram lewat parameter ayat terdeteksi",
    any(t.kode == "haram" and t.baris == 6 for t in temuan), str(temuan))

# Contoh resmi: hanya amanah.ones yang punya temuan (ucap haram di dalam
# tawakkal, baris 23 — demonstrasi penangkapan galat; analisis statis
# tetap melaporkannya). Contoh lain harus bersih.
for berkas in contoh:
    temuan = analisis.analisis_sumber(
        berkas.read_text(encoding="utf-8"), berkas.name)
    if berkas.name == "amanah.ones":
        cek("analisis: amanah.ones hanya temuan tawakkal baris 23",
            len(temuan) == 1 and temuan[0].baris == 23
            and temuan[0].kode == "haram", str(temuan))
    else:
        cek(f"analisis: contoh bersih {berkas.name}", temuan == [],
            "; ".join(str(t) for t in temuan))

with tempfile.TemporaryDirectory() as tmp:
    berkas_buruk = Path(tmp) / "buruk.ones"
    berkas_buruk.write_text(buruk, encoding="utf-8")
    berkas_bersih = Path(tmp) / "bersih.ones"
    berkas_bersih.write_text(bersih, encoding="utf-8")
    kode, keluar, _ = jalankan(
        [ROOT / "alat" / "analisis.py", berkas_buruk])
    cek("analisis CLI exit 1 + nomor baris saat ada temuan",
        kode == 1 and "buruk.ones:6:" in keluar, keluar)
    kode, keluar, _ = jalankan(
        [ROOT / "alat" / "analisis.py", berkas_bersih])
    cek("analisis CLI exit 0 saat bersih",
        kode == 0 and "bersih" in keluar, keluar)

# ---------------------------------------------------------------------------
print("== Ekstensi VS Code ==")
vscode = ROOT / "editor" / "vscode"
paket = json.loads((vscode / "package.json").read_text(encoding="utf-8"))
bahasa = paket["contributes"]["languages"][0]
grammar = paket["contributes"]["grammars"][0]
cek("vscode: language id theones + ekstensi .ones",
    bahasa["id"] == "theones" and ".ones" in bahasa["extensions"])
cek("vscode: grammar terdaftar untuk theones",
    grammar["language"] == "theones"
    and grammar["scopeName"] == "source.theones")
for rel in (bahasa["configuration"], grammar["path"]):
    berkas = (vscode / rel).resolve()
    cek(f"vscode: berkas ada + JSON valid: {rel}",
        berkas.is_file()
        and isinstance(json.loads(berkas.read_text(encoding="utf-8")), dict))
konfig = json.loads((vscode / "language-configuration.json")
                    .read_text(encoding="utf-8"))
cek("vscode: komentar # + kurung terkonfigurasi",
    konfig["comments"]["lineComment"] == "#"
    and ["(", ")"] in konfig["brackets"])
tm = json.loads((vscode / "syntaxes" / "theones.tmLanguage.json")
                .read_text(encoding="utf-8"))
teks_grammar = json.dumps(tm)
cek("vscode: grammar memuat kata kunci + bawaan + tafsir",
    all(k in teks_grammar for k in
        ("bismillah", "tafsir", "tabayyun", "taubat", "hisab",
         "jika_gagal", "pecahan")))
cek("vscode: README ada + jujur soal marketplace",
    "Marketplace" in (vscode / "README.md").read_text(encoding="utf-8"))

print(f"\n{lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
