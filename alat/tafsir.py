#!/usr/bin/env python3
"""Mode --tafsir THE ONES — jelaskan program TANPA menjalankannya.

Penggunaan:
    python3 theones.py --tafsir program.ones
    python3 alat/tafsir.py program.ones

Membaca AST lalu menerangkannya dalam bahasa Indonesia sederhana:
niat program, amanah yang dideklarasikan, gerbang tabayyun/taubat,
titik hisab, perulangan, percabangan, ayat (fungsi), kelas, dan
sumber data haram. Tidak ada pernyataan yang dieksekusi: berkas
tidak dibaca, jaringan tidak disentuh, hisab tidak ditulis.

Batas jujur: ini penjelasan struktur dari AST, bukan bukti program
benar/aman — untuk aliran haram pakai alat/analisis.py, untuk bukti
perilaku jalankan tesnya.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from theones import GalatTheOnes, Parser, lex  # noqa: E402

SUMBER_HARAM = {"haram", "masukan", "baca_berkas", "argumen",
                "ambil_url"}


def _expr(node):
    """Render ekspresi AST jadi teks yang bisa dibaca manusia."""
    jenis = node[0]
    if jenis == "angka":
        return str(node[2])
    if jenis == "teks":
        return f'"{node[2]}"'
    if jenis == "benar":
        return "benar" if node[2] else "salah"
    if jenis == "nama":
        return node[2]
    if jenis == "daftar":
        return "[" + ", ".join(_expr(e) for e in node[2]) + "]"
    if jenis == "kamus":
        return "{" + ", ".join(
            f"{_expr(k)}: {_expr(v)}" for k, v in node[2]) + "}"
    if jenis in ("hitung", "banding"):
        return f"({_expr(node[3])} {node[2]} {_expr(node[4])})"
    if jenis in ("dan", "atau"):
        return f"({_expr(node[2])} {jenis} {_expr(node[3])})"
    if jenis == "tidak":
        return f"tidak {_expr(node[2])}"
    if jenis == "negatif":
        return f"-{_expr(node[2])}"
    if jenis == "indeks":
        return f"{_expr(node[2])}[{_expr(node[3])}]"
    if jenis == "atribut":
        return f"{_expr(node[2])}.{node[3]}"
    if jenis == "panggil":
        return (f"{_expr(node[2])}("
                + ", ".join(_expr(a) for a in node[3]) + ")")
    return jenis


def _panggilan_dalam(node, hasil, terlihat):
    """Kumpulkan nama fungsi yang dipanggil di dalam node apa pun
    (pernyataan/ekspresi/daftar cabang), tiap node sekali saja."""
    if isinstance(node, list):
        for item in node:
            _panggilan_dalam(item, hasil, terlihat)
        return
    if not isinstance(node, tuple) or not node:
        return
    if id(node) in terlihat:
        return
    terlihat.add(id(node))
    if node[0] == "panggil" and isinstance(node[2], tuple):
        fungsi = node[2]
        if fungsi[0] == "nama":
            hasil.append((fungsi[2], node[1], node[3]))
        elif (fungsi[0] == "atribut" and isinstance(fungsi[2], tuple)
              and fungsi[2][0] == "nama"):
            hasil.append((f"{fungsi[2][2]}.{fungsi[3]}", node[1],
                          node[3]))
    if isinstance(node[0], tuple):
        # Pasangan (kondisi, badan) cabang jika: kondisi di node[0].
        _panggilan_dalam(node[0], hasil, terlihat)
    for anak in node[1:]:
        _panggilan_dalam(anak, hasil, terlihat)


class Penjelas:
    def __init__(self):
        self.baris_keluar = []
        self._terlihat_panggilan = set()
        self.ringkasan = {
            "amanah": [], "tabayyun": [], "taubat": [], "hisab": [],
            "sumber_haram": [], "ayat": [], "kelas": [],
        }

    def tulis(self, teks, tingkat=0):
        self.baris_keluar.append("    " * tingkat + teks)

    # -- pernyataan ------------------------------------------------------
    def blok(self, pernyataan_list, tingkat):
        for node in pernyataan_list:
            self.pernyataan(node, tingkat)

    def _catat_panggilan(self, node):
        panggilan = []
        _panggilan_dalam(node, panggilan, self._terlihat_panggilan)
        for nama, baris, argumen in panggilan:
            if nama == "tabayyun":
                pemeriksa = (len(argumen) > 1)
                self.ringkasan["tabayyun"].append((baris, pemeriksa))
            elif nama == "taubat":
                konteks = (_expr(argumen[1]) if len(argumen) > 1
                           else '"teks"')
                self.ringkasan["taubat"].append((baris, konteks))
            elif nama == "hisab.catat":
                self.ringkasan["hisab"].append(baris)
            elif nama in SUMBER_HARAM:
                self.ringkasan["sumber_haram"].append((nama, baris))

    def pernyataan(self, node, tingkat):
        jenis, baris = node[0], node[1]
        self._catat_panggilan(node)
        if jenis == "ayat":
            _, _, nama, parameter, badan = node
            self.ringkasan["ayat"].append(nama)
            param = ", ".join(parameter) or "tanpa parameter"
            peran = (" titik masuk program" if nama == "utama"
                     else "")
            self.tulis(f"Ayat '{nama}' ({param}){peran} — "
                       f"baris {baris}:", tingkat)
            self.blok(badan, tingkat + 1)
        elif jenis == "kelas":
            _, _, nama, medan, metode = node
            self.ringkasan["kelas"].append(nama)
            daftar_medan = ", ".join(
                ("amanah " if amanah else "") + nama_m
                for nama_m, amanah in medan) or "-"
            daftar_metode = ", ".join(m[0] for m in metode) or "-"
            self.tulis(f"Kelas '{nama}' — medan: {daftar_medan}; "
                       f"metode: {daftar_metode} (baris {baris}). "
                       "Medan amanah tidak bisa diubah setelah "
                       "objek dibuat.", tingkat)
            for nama_m, parameter, badan, baris_m in metode:
                self.tulis(f"Metode '{nama_m}'"
                           f"({', '.join(parameter)}) — "
                           f"baris {baris_m}:", tingkat + 1)
                self.blok(badan, tingkat + 2)
        elif jenis == "amanah":
            _, _, nama, expr, wajib_halal = node
            self.ringkasan["amanah"].append(nama)
            syarat = (" dan wajib berstatus halal" if wajib_halal
                      else "")
            self.tulis(f"Titipkan amanah '{nama}' = {_expr(expr)}"
                       f"{syarat}; sesudah ini tidak boleh diubah "
                       f"(baris {baris}).", tingkat)
        elif jenis == "tugas":
            self.tulis(f"Isi variabel '{node[2]}' dengan "
                       f"{_expr(node[3])} (baris {baris}).", tingkat)
        elif jenis == "tugas_indeks":
            self.tulis(f"Ubah isi '{node[2]}' pada kunci "
                       f"{_expr(node[3])} menjadi {_expr(node[4])} "
                       f"(baris {baris}).", tingkat)
        elif jenis == "tugas_medan":
            self.tulis(f"Ubah medan '{node[3]}' milik '{node[2]}' "
                       f"menjadi {_expr(node[4])} (baris {baris}).",
                       tingkat)
        elif jenis == "jika":
            _, _, cabang, selain = node
            for i, (kondisi, badan) in enumerate(cabang):
                kata = "Jika" if i == 0 else "Selain itu jika"
                self.tulis(f"{kata} {_expr(kondisi)} maka "
                           f"(baris {baris}):", tingkat)
                self.blok(badan, tingkat + 1)
            if selain is not None:
                self.tulis("Selain itu:", tingkat)
                self.blok(selain, tingkat + 1)
        elif jenis == "ulangi_kali":
            self.tulis(f"Ulangi {_expr(node[2])} kali "
                       f"(baris {baris}):", tingkat)
            self.blok(node[3], tingkat + 1)
        elif jenis == "ulangi_selama":
            self.tulis(f"Ulangi selama {_expr(node[2])} "
                       f"(baris {baris}):", tingkat)
            self.blok(node[3], tingkat + 1)
        elif jenis == "ulangi_dalam":
            self.tulis(f"Untuk setiap '{node[2]}' di dalam "
                       f"{_expr(node[3])} (baris {baris}):", tingkat)
            self.blok(node[4], tingkat + 1)
        elif jenis == "tawakkal":
            _, _, isi, nama_galat, penangan = node
            self.tulis(f"Ikhtiar dalam tawakkal (baris {baris}):",
                       tingkat)
            self.blok(isi, tingkat + 1)
            if penangan is not None:
                nama = f" sebagai '{nama_galat}'" if nama_galat else ""
                self.tulis(f"Jika gagal{nama}, tangani dengan "
                           "anggun:", tingkat)
                self.blok(penangan, tingkat + 1)
        elif jenis == "impor":
            self.tulis(f"Impor modul {node[2]!r} — ayat-ayatnya "
                       f"dimuat, 'utama'-nya tidak dijalankan "
                       f"(baris {baris}).", tingkat)
        elif jenis == "kembali":
            nilai = _expr(node[2]) if node[2] is not None else "-"
            self.tulis(f"Kembali dengan nilai {nilai} "
                       f"(baris {baris}).", tingkat)
        elif jenis == "berhenti":
            self.tulis(f"Berhenti dari perulangan (baris {baris}).",
                       tingkat)
        elif jenis == "lanjut":
            self.tulis(f"Lanjut ke putaran berikutnya "
                       f"(baris {baris}).", tingkat)
        elif jenis == "expr":
            expr = node[2]
            if expr[0] == "panggil":
                fungsi = expr[2]
                if (fungsi[0] == "atribut"
                        and fungsi[2][0] == "nama"
                        and fungsi[2][2] == "hisab"
                        and fungsi[3] == "catat"):
                    catatan = (_expr(expr[3][0]) if expr[3]
                               else "-")
                    self.tulis(f"Catat ke hisab: {catatan} "
                               f"(baris {baris}).", tingkat)
                    return
                if fungsi[0] == "nama" and fungsi[2] == "ucap":
                    isi = _expr(expr[3][0]) if expr[3] else "-"
                    self.tulis(f"Ucapkan ke layar: {isi} "
                               f"(baris {baris}).", tingkat)
                    return
            self.tulis(f"Jalankan {_expr(expr)} (baris {baris}).",
                       tingkat)
        else:
            self.tulis(f"Pernyataan '{jenis}' (baris {baris}).",
                       tingkat)


def jelaskan(sumber, nama_berkas="(sumber)"):
    """Kembalikan penjelasan program sebagai teks. Tidak menjalankan
    apa pun."""
    try:
        return _jelaskan(sumber, nama_berkas)
    except RecursionError:
        raise GalatTheOnes(
            "Program terlalu dalam bersarang untuk dijelaskan",
            inggris="Program nested too deeply to explain")


def _jelaskan(sumber, nama_berkas="(sumber)"):
    program = Parser(lex(sumber)).parse_program()
    _, niat, surah_list = program
    penjelas = Penjelas()
    penjelas.tulis(f"TAFSIR PROGRAM {nama_berkas}")
    penjelas.tulis("Program dibuka dengan bismillah.")
    penjelas.tulis(f'Niatnya: {niat}')
    penjelas.tulis("")
    for _, baris, nama, isi in surah_list:
        penjelas.tulis(f"Surah '{nama}' (baris {baris}):")
        penjelas.blok(isi, 1)
        penjelas.tulis("")
    r = penjelas.ringkasan
    penjelas.tulis("RINGKASAN AMANAH & GERBANG")
    penjelas.tulis("- Amanah dideklarasikan: "
                   + (", ".join(r["amanah"]) or "tidak ada"))
    if r["sumber_haram"]:
        penjelas.tulis("- Sumber data haram (belum terverifikasi): "
                       + ", ".join(f"{n}() baris {b}"
                                   for n, b in r["sumber_haram"]))
    else:
        penjelas.tulis("- Sumber data haram: tidak ada")
    if r["tabayyun"]:
        penjelas.tulis("- Gerbang tabayyun: " + ", ".join(
            f"baris {b} ({'dengan pemeriksa' if p else 'cek label'})"
            for b, p in r["tabayyun"]))
    else:
        penjelas.tulis("- Gerbang tabayyun: tidak ada")
    if r["taubat"]:
        penjelas.tulis("- Pembersihan taubat: " + ", ".join(
            f"baris {b} konteks {k}" for b, k in r["taubat"]))
    penjelas.tulis("- Titik hisab.catat: "
                   + (", ".join(f"baris {b}" for b in r["hisab"])
                      or "tidak ada — program ini tidak mencatat "
                         "hisab"))
    penjelas.tulis("- Ayat (fungsi): "
                   + (", ".join(r["ayat"]) or "tidak ada"))
    if r["kelas"]:
        penjelas.tulis("- Kelas: " + ", ".join(r["kelas"]))
    penjelas.tulis("")
    penjelas.tulis("Penjelasan ini dari struktur program saja; "
                   "program TIDAK dijalankan.")
    return "\n".join(penjelas.baris_keluar)


def main(argv):
    for aliran in (sys.stdout, sys.stderr):
        try:
            aliran.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) == 2 else 2
    try:
        sumber = Path(argv[1]).read_text(encoding="utf-8")
    except OSError as galat:
        print(f"Galat: tidak bisa membaca {argv[1]}: "
              f"{galat.strerror}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"Galat: {argv[1]} bukan teks UTF-8 yang sah",
              file=sys.stderr)
        return 1
    try:
        print(jelaskan(sumber, argv[1]))
    except GalatTheOnes as galat:
        print(f"Galat: {galat}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
