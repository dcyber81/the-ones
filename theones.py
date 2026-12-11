#!/usr/bin/env python3
"""
THE ONES — interpreter v0.2

Bahasa pemrograman berdasarkan Al-Qur'an, gagasan Miftahul Amin (Miftah).
Al-Qur'an adalah petunjuk bagi umat manusia sampai akhir zaman;
prinsip-prinsipnya diaplikasikan ke dalam pemrograman.

Penggunaan:
    python3 theones.py program.ones
"""

import ast
import re
import sys
from pathlib import Path

VERSI = "0.2.0"


# ---------------------------------------------------------------------------
# Galat (error)
# ---------------------------------------------------------------------------

class GalatTheOnes(Exception):
    """Galat program THE ONES, dengan nomor baris bila diketahui."""

    def __init__(self, pesan, baris=None):
        self.pesan = pesan
        self.baris = baris
        super().__init__(pesan)

    def __str__(self):
        if self.baris:
            return f"Baris {self.baris}: {self.pesan}"
        return self.pesan


class _Kembali(Exception):
    def __init__(self, nilai):
        self.nilai = nilai


class _Berhenti(Exception):
    pass


class _Lanjut(Exception):
    pass


# ---------------------------------------------------------------------------
# Nilai dengan status halal/haram (taint tracking)
# ---------------------------------------------------------------------------

class Nilai:
    """Sebuah nilai THE ONES. `haram=True` berarti data belum terverifikasi
    (mis. masukan dari luar) dan tidak boleh mengalir ke konteks halal
    seperti ucap() sebelum dibersihkan dengan taubat()."""

    __slots__ = ("isi", "haram")

    def __init__(self, isi, haram=False):
        self.isi = isi
        self.haram = haram

    def __repr__(self):
        tanda = " [haram]" if self.haram else ""
        return f"Nilai({self.isi!r}{tanda})"


def _gabung_haram(*nilai):
    return any(isinstance(n, Nilai) and n.haram for n in nilai)


def format_nilai(nilai):
    """Format nilai untuk ucap()."""
    isi = nilai.isi if isinstance(nilai, Nilai) else nilai
    if isi is True:
        return "benar"
    if isi is False:
        return "salah"
    if isi is None:
        return "kosong"
    if isinstance(isi, float) and isi.is_integer():
        return str(int(isi))
    if isinstance(isi, list):
        return "[" + ", ".join(format_nilai(x) for x in isi) + "]"
    return str(isi)


def kebenaran(nilai):
    isi = nilai.isi if isinstance(nilai, Nilai) else nilai
    if isi is None or isi is False:
        return False
    if isinstance(isi, (int, float)) and isi == 0:
        return False
    if isinstance(isi, (str, list)) and len(isi) == 0:
        return False
    return True


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

KATA_KUNCI = {
    "bismillah", "niat", "surah", "ayat", "jika", "maka", "selain",
    "ulangi", "kali", "selama", "dalam", "amanah", "kembali", "tawakkal",
    "jika_gagal", "berhenti", "lanjut", "benar", "salah", "dan", "atau",
    "tidak", "halal", "tafsir", "impor",
}

_TOKEN_RE = re.compile(r"""
    (?P<spasi>[ \t]+)
  | (?P<angka>\d+(?:\.\d+)?)
  | (?P<teks>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
  | (?P<nama>[A-Za-z_À-￿][A-Za-z0-9_À-￿]*)
  | (?P<op>==|!=|<=|>=|//|[-+*/%<>=(),:\[\].])
""", re.VERBOSE)


class Token:
    __slots__ = ("jenis", "nilai", "baris")

    def __init__(self, jenis, nilai, baris):
        self.jenis = jenis      # NAMA, ANGKA, TEKS, OP, NEWLINE, INDENT, DEDENT, EOF
        self.nilai = nilai
        self.baris = baris

    def __repr__(self):
        return f"Token({self.jenis}, {self.nilai!r}, baris={self.baris})"


def _buang_komentar(baris_teks):
    """Buang komentar # di luar string."""
    dalam_string = None
    i = 0
    while i < len(baris_teks):
        c = baris_teks[i]
        if dalam_string:
            if c == "\\":
                i += 2
                continue
            if c == dalam_string:
                dalam_string = None
        elif c in "\"'":
            dalam_string = c
        elif c == "#":
            return baris_teks[:i]
        i += 1
    return baris_teks


def lex(sumber):
    token = []
    tumpukan_indent = [0]
    kedalaman_kurung = 0  # >0 berarti baris lanjutan di dalam () atau []
    for nomor, baris_mentah in enumerate(sumber.splitlines(), start=1):
        baris = _buang_komentar(baris_mentah.expandtabs(4))
        if not baris.strip():
            continue
        if kedalaman_kurung == 0 and baris.strip().startswith("tafsir:"):
            continue  # komentar dokumentasi
        if kedalaman_kurung == 0:
            indent = len(baris) - len(baris.lstrip(" "))
            if indent > tumpukan_indent[-1]:
                tumpukan_indent.append(indent)
                token.append(Token("INDENT", None, nomor))
            while indent < tumpukan_indent[-1]:
                tumpukan_indent.pop()
                token.append(Token("DEDENT", None, nomor))
            if indent != tumpukan_indent[-1]:
                raise GalatTheOnes("Indentasi tidak konsisten", nomor)
        pos = 0
        isi = baris.strip()
        while pos < len(isi):
            m = _TOKEN_RE.match(isi, pos)
            if not m:
                raise GalatTheOnes(f"Karakter tidak dikenal: {isi[pos]!r}", nomor)
            pos = m.end()
            jenis = m.lastgroup
            teks = m.group()
            if jenis == "spasi":
                continue
            if jenis == "angka":
                nilai = float(teks) if "." in teks else int(teks)
                token.append(Token("ANGKA", nilai, nomor))
            elif jenis == "teks":
                try:
                    nilai = ast.literal_eval(teks)
                except (ValueError, SyntaxError):
                    raise GalatTheOnes("Teks (string) tidak valid", nomor)
                token.append(Token("TEKS", nilai, nomor))
            elif jenis == "nama":
                token.append(Token("NAMA", teks, nomor))
            else:
                if teks in ("(", "["):
                    kedalaman_kurung += 1
                elif teks in (")", "]"):
                    kedalaman_kurung -= 1
                token.append(Token("OP", teks, nomor))
        if kedalaman_kurung == 0:
            token.append(Token("NEWLINE", None, nomor))
    while len(tumpukan_indent) > 1:
        tumpukan_indent.pop()
        token.append(Token("DEDENT", None, token[-1].baris if token else 1))
    token.append(Token("EOF", None, token[-1].baris if token else 1))
    return token


# ---------------------------------------------------------------------------
# AST
# ---------------------------------------------------------------------------
# Node direpresentasikan sebagai tuple (jenis, baris, ...).

class Parser:
    def __init__(self, token):
        self.token = token
        self.pos = 0

    # -- util ---------------------------------------------------------------
    def lihat(self, geser=0):
        i = min(self.pos + geser, len(self.token) - 1)
        return self.token[i]

    def ambil(self):
        t = self.token[self.pos]
        if self.pos < len(self.token) - 1:
            self.pos += 1
        return t

    def cocok_op(self, op):
        t = self.lihat()
        return t.jenis == "OP" and t.nilai == op

    def cocok_nama(self, nama):
        t = self.lihat()
        return t.jenis == "NAMA" and t.nilai == nama

    def harap_op(self, op, pesan=None):
        t = self.lihat()
        if not self.cocok_op(op):
            raise GalatTheOnes(pesan or f"Diharapkan '{op}', ditemukan {t.nilai!r}", t.baris)
        return self.ambil()

    def harap_nama(self, nama=None, pesan=None):
        t = self.lihat()
        if t.jenis != "NAMA" or (nama is not None and t.nilai != nama):
            raise GalatTheOnes(
                pesan or f"Diharapkan '{nama}', ditemukan {t.nilai!r}", t.baris)
        return self.ambil()

    def harap_newline(self):
        t = self.lihat()
        if t.jenis not in ("NEWLINE", "EOF"):
            raise GalatTheOnes(f"Diharapkan akhir baris, ditemukan {t.nilai!r}", t.baris)
        if t.jenis == "NEWLINE":
            self.ambil()

    # -- program -------------------------------------------------------------
    def parse_program(self):
        # bismillah wajib di baris pertama
        if not self.cocok_nama("bismillah"):
            t = self.lihat()
            raise GalatTheOnes(
                "Program harus dibuka dengan 'bismillah'", t.baris)
        self.ambil()
        self.harap_newline()

        # niat wajib
        if not self.cocok_nama("niat"):
            t = self.lihat()
            raise GalatTheOnes(
                "Program tanpa niat tidak boleh berjalan. "
                "Tulis: niat: \"tujuan program\"", t.baris)
        baris_niat = self.ambil().baris
        self.harap_op(":", "Setelah 'niat' diharapkan ':'")
        bagian = []
        while self.lihat().jenis not in ("NEWLINE", "EOF"):
            bagian.append(str(self.ambil().nilai))
        niat = " ".join(bagian).strip()
        if not niat:
            raise GalatTheOnes("Niat tidak boleh kosong", baris_niat)
        self.harap_newline()

        surah_list = []
        while self.lihat().jenis != "EOF":
            surah_list.append(self.parse_surah())
        if not surah_list:
            raise GalatTheOnes("Program harus memiliki minimal satu 'surah'")
        return ("program", niat, surah_list)

    def parse_surah(self):
        baris = self.harap_nama("surah", "Diharapkan 'surah'").baris
        nama = self.harap_nama(pesan="Setelah 'surah' diharapkan nama surah").nilai
        self.harap_op(":", "Setelah nama surah diharapkan ':'")
        self.harap_newline()
        isi = self.parse_blok()
        return ("surah", baris, nama, isi)

    def parse_blok(self):
        t = self.lihat()
        if t.jenis != "INDENT":
            raise GalatTheOnes("Diharapkan blok menjorok (indentasi)", t.baris)
        self.ambil()
        pernyataan = []
        while self.lihat().jenis not in ("DEDENT", "EOF"):
            pernyataan.append(self.parse_pernyataan())
        if self.lihat().jenis == "DEDENT":
            self.ambil()
        return pernyataan

    # -- pernyataan -----------------------------------------------------------
    def parse_pernyataan(self):
        t = self.lihat()

        if self.cocok_nama("ayat"):
            return self.parse_ayat()

        if self.cocok_nama("jika"):
            return self.parse_jika()

        if self.cocok_nama("ulangi"):
            return self.parse_ulangi()

        if self.cocok_nama("tawakkal"):
            return self.parse_tawakkal()

        if self.cocok_nama("impor"):
            baris = self.ambil().baris
            t_jalur = self.lihat()
            if t_jalur.jenis != "TEKS":
                raise GalatTheOnes(
                    'Setelah \'impor\' diharapkan jalur berkas, mis. impor "modul.ones"',
                    t_jalur.baris)
            jalur = self.ambil().nilai
            self.harap_newline()
            return ("impor", baris, jalur)

        if self.cocok_nama("amanah"):
            baris = self.ambil().baris
            nama = self.harap_nama(pesan="Setelah 'amanah' diharapkan nama variabel").nilai
            wajib_halal = False
            if self.cocok_op(":"):
                self.ambil()
                self.harap_nama("halal", "Setelah ':' pada amanah hanya boleh 'halal'")
                wajib_halal = True
            self.harap_op("=", "Setelah nama amanah diharapkan '='")
            expr = self.parse_expr()
            self.harap_newline()
            return ("amanah", baris, nama, expr, wajib_halal)

        if self.cocok_nama("kembali"):
            baris = self.ambil().baris
            if self.lihat().jenis in ("NEWLINE", "EOF"):
                self.harap_newline()
                return ("kembali", baris, None)
            expr = self.parse_expr()
            self.harap_newline()
            return ("kembali", baris, expr)

        if self.cocok_nama("berhenti"):
            baris = self.ambil().baris
            self.harap_newline()
            return ("berhenti", baris)

        if self.cocok_nama("lanjut"):
            baris = self.ambil().baris
            self.harap_newline()
            return ("lanjut", baris)

        # penugasan: nama = expr
        if t.jenis == "NAMA" and self.lihat(1).jenis == "OP" and self.lihat(1).nilai == "=":
            nama = self.ambil().nilai
            self.ambil()  # =
            expr = self.parse_expr()
            self.harap_newline()
            return ("tugas", t.baris, nama, expr)

        # pernyataan ekspresi (mis. ucap(...), hisab.catat(...), panggil ayat)
        expr = self.parse_expr()
        self.harap_newline()
        return ("expr", t.baris, expr)

    def parse_ayat(self):
        baris = self.harap_nama("ayat").baris
        nama = self.harap_nama(pesan="Setelah 'ayat' diharapkan nama fungsi").nilai
        parameter = []
        if self.cocok_op("("):
            self.ambil()
            if not self.cocok_op(")"):
                while True:
                    parameter.append(
                        self.harap_nama(pesan="Diharapkan nama parameter").nilai)
                    if self.cocok_op(","):
                        self.ambil()
                        continue
                    break
            self.harap_op(")", "Diharapkan ')' setelah parameter")
        self.harap_op(":", "Setelah nama ayat diharapkan ':'")
        self.harap_newline()
        isi = self.parse_blok()
        return ("ayat", baris, nama, parameter, isi)

    def parse_jika(self):
        baris = self.harap_nama("jika").baris
        kondisi = self.parse_expr()
        self.harap_nama("maka", "Setelah kondisi 'jika' diharapkan 'maka'")
        self.harap_op(":", "Setelah 'maka' diharapkan ':'")
        self.harap_newline()
        cabang = [(kondisi, self.parse_blok())]
        selain = None
        while self.cocok_nama("selain"):
            self.ambil()
            if self.cocok_nama("jika"):
                self.ambil()
                kondisi2 = self.parse_expr()
                self.harap_nama("maka", "Setelah kondisi 'selain jika' diharapkan 'maka'")
                self.harap_op(":")
                self.harap_newline()
                cabang.append((kondisi2, self.parse_blok()))
            else:
                self.harap_op(":", "Setelah 'selain' diharapkan ':'")
                self.harap_newline()
                selain = self.parse_blok()
                break
        return ("jika", baris, cabang, selain)

    def parse_ulangi(self):
        baris = self.harap_nama("ulangi").baris
        if self.cocok_nama("selama"):
            self.ambil()
            kondisi = self.parse_expr()
            self.harap_op(":", "Setelah kondisi 'ulangi selama' diharapkan ':'")
            self.harap_newline()
            return ("ulangi_selama", baris, kondisi, self.parse_blok())
        # ulangi nama dalam daftar:
        if (self.lihat().jenis == "NAMA"
                and self.lihat(1).jenis == "NAMA"
                and self.lihat(1).nilai == "dalam"):
            nama = self.ambil().nilai
            self.ambil()  # dalam
            daftar = self.parse_expr()
            self.harap_op(":", "Setelah 'ulangi ... dalam ...' diharapkan ':'")
            self.harap_newline()
            return ("ulangi_dalam", baris, nama, daftar, self.parse_blok())
        # ulangi N kali:
        jumlah = self.parse_expr()
        self.harap_nama("kali", "Setelah jumlah 'ulangi' diharapkan 'kali'")
        self.harap_op(":", "Setelah 'kali' diharapkan ':'")
        self.harap_newline()
        return ("ulangi_kali", baris, jumlah, self.parse_blok())

    def parse_tawakkal(self):
        baris = self.harap_nama("tawakkal").baris
        self.harap_op(":", "Setelah 'tawakkal' diharapkan ':'")
        self.harap_newline()
        isi = self.parse_blok()
        penangan = None
        nama_galat = None
        if self.cocok_nama("jika_gagal"):
            self.ambil()
            if self.lihat().jenis == "NAMA":
                nama_galat = self.ambil().nilai
            self.harap_op(":", "Setelah 'jika_gagal' diharapkan ':'")
            self.harap_newline()
            penangan = self.parse_blok()
        return ("tawakkal", baris, isi, nama_galat, penangan)

    # -- ekspresi -------------------------------------------------------------
    def parse_expr(self):
        return self.parse_atau()

    def parse_atau(self):
        kiri = self.parse_dan()
        while self.cocok_nama("atau"):
            baris = self.ambil().baris
            kanan = self.parse_dan()
            kiri = ("atau", baris, kiri, kanan)
        return kiri

    def parse_dan(self):
        kiri = self.parse_banding()
        while self.cocok_nama("dan"):
            baris = self.ambil().baris
            kanan = self.parse_banding()
            kiri = ("dan", baris, kiri, kanan)
        return kiri

    def parse_banding(self):
        kiri = self.parse_jumlah()
        while self.lihat().jenis == "OP" and self.lihat().nilai in (
                "==", "!=", "<", "<=", ">", ">="):
            op = self.ambil()
            kanan = self.parse_jumlah()
            kiri = ("banding", op.baris, op.nilai, kiri, kanan)
        return kiri

    def parse_jumlah(self):
        kiri = self.parse_kali()
        while self.lihat().jenis == "OP" and self.lihat().nilai in ("+", "-"):
            op = self.ambil()
            kanan = self.parse_kali()
            kiri = ("hitung", op.baris, op.nilai, kiri, kanan)
        return kiri

    def parse_kali(self):
        kiri = self.parse_uner()
        while self.lihat().jenis == "OP" and self.lihat().nilai in ("*", "/", "//", "%"):
            op = self.ambil()
            kanan = self.parse_uner()
            kiri = ("hitung", op.baris, op.nilai, kiri, kanan)
        return kiri

    def parse_uner(self):
        if self.cocok_nama("tidak"):
            baris = self.ambil().baris
            return ("tidak", baris, self.parse_uner())
        if self.cocok_op("-"):
            baris = self.ambil().baris
            return ("negatif", baris, self.parse_uner())
        return self.parse_pasca()

    def parse_pasca(self):
        node = self.parse_atom()
        while True:
            if self.cocok_op("("):
                baris = self.ambil().baris
                argumen = []
                if not self.cocok_op(")"):
                    while True:
                        argumen.append(self.parse_expr())
                        if self.cocok_op(","):
                            self.ambil()
                            continue
                        break
                self.harap_op(")", "Diharapkan ')' setelah argumen")
                node = ("panggil", baris, node, argumen)
            elif self.cocok_op("["):
                baris = self.ambil().baris
                indeks = self.parse_expr()
                self.harap_op("]", "Diharapkan ']' setelah indeks")
                node = ("indeks", baris, node, indeks)
            elif self.cocok_op("."):
                baris = self.ambil().baris
                atribut = self.harap_nama(
                    pesan="Setelah '.' diharapkan nama atribut").nilai
                node = ("atribut", baris, node, atribut)
            else:
                return node

    def parse_atom(self):
        t = self.lihat()
        if t.jenis == "ANGKA":
            self.ambil()
            return ("angka", t.baris, t.nilai)
        if t.jenis == "TEKS":
            self.ambil()
            return ("teks", t.baris, t.nilai)
        if t.jenis == "NAMA":
            self.ambil()
            if t.nilai == "benar":
                return ("benar", t.baris, True)
            if t.nilai == "salah":
                return ("benar", t.baris, False)
            return ("nama", t.baris, t.nilai)
        if self.cocok_op("("):
            self.ambil()
            node = self.parse_expr()
            self.harap_op(")", "Diharapkan ')'")
            return node
        if self.cocok_op("["):
            baris = self.ambil().baris
            elemen = []
            if not self.cocok_op("]"):
                while True:
                    elemen.append(self.parse_expr())
                    if self.cocok_op(","):
                        self.ambil()
                        continue
                    break
            self.harap_op("]", "Diharapkan ']' setelah daftar")
            return ("daftar", baris, elemen)
        raise GalatTheOnes(f"Ekspresi tidak dikenal: {t.nilai!r}", t.baris)


# ---------------------------------------------------------------------------
# Interpreter
# ---------------------------------------------------------------------------

class Lingkungan:
    """Ruang lingkup variabel. Setiap entri: (Nilai, adalah_amanah)."""

    def __init__(self, induk=None):
        self.variabel = {}
        self.induk = induk

    def cari(self, nama):
        if nama in self.variabel:
            return self.variabel[nama]
        if self.induk is not None:
            return self.induk.cari(nama)
        return None

    def tetapkan(self, nama, nilai, baris, amanah=False):
        ada = self.cari(nama)
        if ada is not None and ada[1]:
            raise GalatTheOnes(
                f"'{nama}' adalah amanah dan tidak boleh diubah", baris)
        if amanah and nama in self.variabel:
            raise GalatTheOnes(f"'{nama}' sudah dideklarasikan", baris)
        self.variabel[nama] = (nilai, amanah)


class Interpreter:
    def __init__(self, direktori="."):
        self.ayat = {}          # nama -> (parameter, isi, baris)
        self.hisab = []         # jejak audit
        self.global_env = Lingkungan()
        # Direktori program yang sedang berjalan: acuan impor & baca_berkas.
        self.direktori = Path(direktori)
        self.diimpor = set()    # jalur absolut berkas yang sudah diimpor

    # -- program -------------------------------------------------------------
    def jalankan(self, program):
        _, niat, surah_list = program
        self.niat = niat
        # Daftarkan semua ayat dulu agar bisa saling memanggil.
        for _, _, _, isi in surah_list:
            for pernyataan in isi:
                if pernyataan[0] == "ayat":
                    _, baris, nama, parameter, badan = pernyataan
                    self.ayat[nama] = (parameter, badan, baris)
        # Jalankan pernyataan tingkat surah (di luar ayat).
        for _, _, _, isi in surah_list:
            for pernyataan in isi:
                if pernyataan[0] != "ayat":
                    self.eksekusi(pernyataan, self.global_env)
        # Panggil ayat utama bila ada.
        if "utama" in self.ayat:
            self.panggil_ayat("utama", [], None)
        # Jejak hisab dicetak di akhir.
        if self.hisab:
            print("=== HISAB ===")
            for i, catatan in enumerate(self.hisab, start=1):
                print(f"{i}. {catatan}")

    def eksekusi_impor(self, jalur, baris):
        """impor "modul.ones" — muat surah lain: ayat-ayatnya didaftarkan,
        pernyataan tingkat surahnya dijalankan, ayat 'utama' modul TIDAK
        dipanggil (itu titik masuk program utama saja). Impor berputar
        dan nama ayat yang bentrok ditolak."""
        if Path(jalur).is_absolute():
            raise GalatTheOnes(
                "Jalur impor harus relatif terhadap program", baris)
        berkas = (self.direktori / jalur).resolve()
        if str(berkas) in self.diimpor:
            raise GalatTheOnes(
                f"Impor berputar/berulang: {jalur}", baris)
        try:
            sumber = berkas.read_text(encoding="utf-8")
        except OSError as galat:
            raise GalatTheOnes(
                f"Tidak bisa mengimpor {jalur}: {galat.strerror}", baris)
        self.diimpor.add(str(berkas))
        _, _, surah_list = Parser(lex(sumber)).parse_program()
        for _, _, _, isi in surah_list:
            for pernyataan in isi:
                if pernyataan[0] == "ayat":
                    _, baris_def, nama, parameter, badan = pernyataan
                    if nama == "utama":
                        continue  # utama milik program utama
                    if nama in self.ayat:
                        raise GalatTheOnes(
                            f"Ayat '{nama}' dari impor {jalur} bentrok "
                            "dengan ayat yang sudah ada", baris)
                    self.ayat[nama] = (parameter, badan, baris_def)
        direktori_lama = self.direktori
        self.direktori = berkas.parent
        try:
            for _, _, _, isi in surah_list:
                for pernyataan in isi:
                    if pernyataan[0] != "ayat":
                        self.eksekusi(pernyataan, self.global_env)
        finally:
            self.direktori = direktori_lama

    # -- pernyataan -----------------------------------------------------------
    def eksekusi_blok(self, blok, env):
        for pernyataan in blok:
            self.eksekusi(pernyataan, env)

    def eksekusi(self, node, env):
        jenis = node[0]
        baris = node[1]

        if jenis == "ayat":
            return  # sudah didaftarkan
        if jenis == "impor":
            self.eksekusi_impor(node[2], baris)
            return
        if jenis == "tugas":
            _, _, nama, expr = node
            env.tetapkan(nama, self.nilai_expr(expr, env), baris)
            return
        if jenis == "amanah":
            _, _, nama, expr, wajib_halal = node
            nilai = self.nilai_expr(expr, env)
            if wajib_halal and nilai.haram:
                raise GalatTheOnes(
                    f"Data haram tidak boleh masuk amanah halal '{nama}'. "
                    "Bersihkan dulu dengan taubat()", baris)
            env.tetapkan(nama, nilai, baris, amanah=True)
            return
        if jenis == "expr":
            self.nilai_expr(node[2], env)
            return
        if jenis == "jika":
            _, _, cabang, selain = node
            for kondisi, blok in cabang:
                if kebenaran(self.nilai_expr(kondisi, env)):
                    self.eksekusi_blok(blok, env)
                    return
            if selain is not None:
                self.eksekusi_blok(selain, env)
            return
        if jenis == "ulangi_kali":
            _, _, jumlah_expr, blok = node
            jumlah = self.nilai_expr(jumlah_expr, env)
            if not isinstance(jumlah.isi, (int, float)):
                raise GalatTheOnes("'ulangi ... kali' membutuhkan angka", baris)
            for _ in range(int(jumlah.isi)):
                try:
                    self.eksekusi_blok(blok, env)
                except _Berhenti:
                    break
                except _Lanjut:
                    continue
            return
        if jenis == "ulangi_selama":
            _, _, kondisi, blok = node
            while kebenaran(self.nilai_expr(kondisi, env)):
                try:
                    self.eksekusi_blok(blok, env)
                except _Berhenti:
                    break
                except _Lanjut:
                    continue
            return
        if jenis == "ulangi_dalam":
            _, _, nama, daftar_expr, blok = node
            daftar = self.nilai_expr(daftar_expr, env)
            if not isinstance(daftar.isi, list):
                raise GalatTheOnes("'ulangi ... dalam ...' membutuhkan daftar", baris)
            for elemen in daftar.isi:
                env.tetapkan(nama, elemen, baris)
                try:
                    self.eksekusi_blok(blok, env)
                except _Berhenti:
                    break
                except _Lanjut:
                    continue
            return
        if jenis == "kembali":
            nilai = self.nilai_expr(node[2], env) if node[2] is not None else Nilai(None)
            raise _Kembali(nilai)
        if jenis == "berhenti":
            raise _Berhenti()
        if jenis == "lanjut":
            raise _Lanjut()
        if jenis == "tawakkal":
            _, _, isi, nama_galat, penangan = node
            try:
                self.eksekusi_blok(isi, env)
            except GalatTheOnes as galat:
                if penangan is not None:
                    if nama_galat:
                        env.tetapkan(nama_galat, Nilai(str(galat)), baris)
                    self.eksekusi_blok(penangan, env)
                else:
                    print(f"Tawakkal: {galat}")
            return
        raise GalatTheOnes(f"Pernyataan tidak dikenal: {jenis}", baris)

    # -- ekspresi -------------------------------------------------------------
    def nilai_expr(self, node, env):
        jenis = node[0]
        baris = node[1]

        if jenis in ("angka", "teks", "benar"):
            return Nilai(node[2])
        if jenis == "daftar":
            elemen = [self.nilai_expr(e, env) for e in node[2]]
            return Nilai(elemen, haram=_gabung_haram(*elemen))
        if jenis == "nama":
            nama = node[2]
            ada = env.cari(nama)
            if ada is None:
                raise GalatTheOnes(f"Variabel '{nama}' belum dideklarasikan", baris)
            return ada[0]
        if jenis == "tidak":
            return Nilai(not kebenaran(self.nilai_expr(node[2], env)))
        if jenis == "negatif":
            nilai = self.nilai_expr(node[2], env)
            if not isinstance(nilai.isi, (int, float)):
                raise GalatTheOnes("Tanda '-' hanya untuk angka", baris)
            return Nilai(-nilai.isi, haram=nilai.haram)
        if jenis == "dan":
            kiri = self.nilai_expr(node[2], env)
            if not kebenaran(kiri):
                return Nilai(False)
            return Nilai(kebenaran(self.nilai_expr(node[3], env)))
        if jenis == "atau":
            kiri = self.nilai_expr(node[2], env)
            if kebenaran(kiri):
                return Nilai(True)
            return Nilai(kebenaran(self.nilai_expr(node[3], env)))
        if jenis == "banding":
            _, _, op, kiri_node, kanan_node = node
            kiri = self.nilai_expr(kiri_node, env)
            kanan = self.nilai_expr(kanan_node, env)
            a, b = kiri.isi, kanan.isi
            try:
                hasil = {
                    "==": a == b, "!=": a != b, "<": a < b,
                    "<=": a <= b, ">": a > b, ">=": a >= b,
                }[op]
            except TypeError:
                raise GalatTheOnes(
                    f"Tidak bisa membandingkan {type(a).__name__} {op} "
                    f"{type(b).__name__}", baris)
            return Nilai(hasil)
        if jenis == "hitung":
            _, _, op, kiri_node, kanan_node = node
            kiri = self.nilai_expr(kiri_node, env)
            kanan = self.nilai_expr(kanan_node, env)
            return self.hitung(op, kiri, kanan, baris)
        if jenis == "indeks":
            _, _, wadah_node, indeks_node = node
            wadah = self.nilai_expr(wadah_node, env)
            indeks = self.nilai_expr(indeks_node, env)
            if not isinstance(wadah.isi, (list, str)):
                raise GalatTheOnes("Hanya daftar/teks yang bisa diindeks", baris)
            if not isinstance(indeks.isi, (int, float)):
                raise GalatTheOnes("Indeks harus angka", baris)
            try:
                elemen = wadah.isi[int(indeks.isi)]
            except IndexError:
                raise GalatTheOnes("Indeks di luar jangkauan", baris)
            if isinstance(elemen, Nilai):
                return Nilai(elemen.isi, haram=elemen.haram or wadah.haram)
            return Nilai(elemen, haram=wadah.haram)
        if jenis == "atribut":
            # Satu-satunya atribut bawaan: hisab.catat
            _, _, objek_node, atribut = node
            if objek_node[0] == "nama" and objek_node[2] == "hisab" and atribut == "catat":
                return Nilai(("__hisab_catat__",))
            raise GalatTheOnes(f"Atribut '{atribut}' tidak dikenal", baris)
        if jenis == "panggil":
            return self.panggil(node, env)
        raise GalatTheOnes(f"Ekspresi tidak dikenal: {jenis}", baris)

    def hitung(self, op, kiri, kanan, baris):
        a, b = kiri.isi, kanan.isi
        haram = kiri.haram or kanan.haram
        if op == "+" and (isinstance(a, str) or isinstance(b, str)):
            return Nilai(format_nilai(kiri) + format_nilai(kanan), haram=haram)
        if op == "+" and isinstance(a, list) and isinstance(b, list):
            return Nilai(a + b, haram=haram)
        if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            raise GalatTheOnes(
                f"Operator '{op}' membutuhkan angka", baris)
        try:
            hasil = {
                "+": a + b, "-": a - b, "*": a * b,
                "/": a / b, "//": a // b, "%": a % b,
            }[op]
        except ZeroDivisionError:
            raise GalatTheOnes("Pembagian dengan nol", baris)
        return Nilai(hasil, haram=haram)

    # -- pemanggilan -----------------------------------------------------------
    def panggil(self, node, env):
        _, baris, fungsi_node, argumen_node = node
        argumen = [self.nilai_expr(a, env) for a in argumen_node]

        # hisab.catat(...)
        if fungsi_node[0] == "atribut":
            penanda = self.nilai_expr(fungsi_node, env)
            if penanda.isi == ("__hisab_catat__",):
                return self.builtin_hisab_catat(argumen, baris)

        if fungsi_node[0] != "nama":
            raise GalatTheOnes("Hanya ayat/fungsi bawaan yang bisa dipanggil", baris)
        nama = fungsi_node[2]

        builtin = {
            "ucap": self.builtin_ucap,
            "tabayyun": self.builtin_tabayyun,
            "taubat": self.builtin_taubat,
            "halal": self.builtin_halal,
            "haram": self.builtin_haram,
            "panjang": self.builtin_panjang,
            "teks": self.builtin_teks,
            "angka": self.builtin_angka,
            "masukan": self.builtin_masukan,
            "baca_berkas": self.builtin_baca_berkas,
            "tambah": self.builtin_tambah,
            "potong": self.builtin_potong,
            "pisah": self.builtin_pisah,
            "gabung": self.builtin_gabung,
            "huruf_besar": self.builtin_huruf_besar,
            "huruf_kecil": self.builtin_huruf_kecil,
            "rapikan": self.builtin_rapikan,
            "ganti": self.builtin_ganti,
            "mengandung": self.builtin_mengandung,
        }
        if nama in builtin:
            return builtin[nama](argumen, baris)
        if nama in self.ayat:
            return self.panggil_ayat(nama, argumen, baris)
        raise GalatTheOnes(f"Ayat/fungsi '{nama}' tidak ditemukan", baris)

    def panggil_ayat(self, nama, argumen, baris):
        parameter, badan, baris_def = self.ayat[nama]
        if len(argumen) != len(parameter):
            raise GalatTheOnes(
                f"Ayat '{nama}' membutuhkan {len(parameter)} argumen, "
                f"diberikan {len(argumen)}", baris or baris_def)
        env = Lingkungan(induk=self.global_env)
        for nama_param, nilai in zip(parameter, argumen):
            env.variabel[nama_param] = (nilai, False)
        try:
            self.eksekusi_blok(badan, env)
        except _Kembali as kembali:
            return kembali.nilai
        return Nilai(None)

    # -- fungsi bawaan -----------------------------------------------------------
    def _satu_argumen(self, nama, argumen, baris):
        if len(argumen) != 1:
            raise GalatTheOnes(f"{nama}() membutuhkan tepat 1 argumen", baris)
        return argumen[0]

    def builtin_ucap(self, argumen, baris):
        if not argumen:
            print()
            return Nilai(None)
        for nilai in argumen:
            if nilai.haram:
                raise GalatTheOnes(
                    "Data haram tidak boleh diucapkan. "
                    "Verifikasi dengan tabayyun() dan bersihkan dengan taubat() dulu",
                    baris)
        print(" ".join(format_nilai(n) for n in argumen))
        return Nilai(None)

    def builtin_tabayyun(self, argumen, baris):
        """Verifikasi: benar bila nilai ada dan halal; salah bila haram/kosong."""
        nilai = self._satu_argumen("tabayyun", argumen, baris)
        if nilai.haram:
            return Nilai(False)
        if nilai.isi is None:
            return Nilai(False)
        if isinstance(nilai.isi, (str, list)) and len(nilai.isi) == 0:
            return Nilai(False)
        return Nilai(True)

    def builtin_taubat(self, argumen, baris):
        """Bersihkan data haram menjadi halal (sanitasi)."""
        nilai = self._satu_argumen("taubat", argumen, baris)
        isi = nilai.isi
        if isinstance(isi, str):
            isi = re.sub(r"""[<>"'`]""", "", isi).strip()
        return Nilai(isi, haram=False)

    def builtin_halal(self, argumen, baris):
        """Tandai data sebagai halal (sumber terpercaya)."""
        nilai = self._satu_argumen("halal", argumen, baris)
        return Nilai(nilai.isi, haram=False)

    def builtin_haram(self, argumen, baris):
        """Tandai data sebagai haram (belum terverifikasi)."""
        nilai = self._satu_argumen("haram", argumen, baris)
        return Nilai(nilai.isi, haram=True)

    def builtin_panjang(self, argumen, baris):
        nilai = self._satu_argumen("panjang", argumen, baris)
        if not isinstance(nilai.isi, (str, list)):
            raise GalatTheOnes("panjang() hanya untuk teks/daftar", baris)
        return Nilai(len(nilai.isi), haram=nilai.haram)

    def builtin_teks(self, argumen, baris):
        nilai = self._satu_argumen("teks", argumen, baris)
        return Nilai(format_nilai(nilai), haram=nilai.haram)

    def builtin_angka(self, argumen, baris):
        nilai = self._satu_argumen("angka", argumen, baris)
        try:
            hasil = float(nilai.isi)
        except (TypeError, ValueError):
            raise GalatTheOnes(
                f"Tidak bisa mengubah {format_nilai(nilai)!r} menjadi angka", baris)
        if hasil.is_integer():
            hasil = int(hasil)
        return Nilai(hasil, haram=nilai.haram)

    def builtin_masukan(self, argumen, baris):
        """Baca masukan pengguna. Hasilnya selalu haram sampai ditaubatkan."""
        prompt = format_nilai(argumen[0]) if argumen else ""
        if argumen and argumen[0].haram:
            raise GalatTheOnes("Prompt masukan tidak boleh haram", baris)
        try:
            teks = input(prompt)
        except EOFError:
            teks = ""
        return Nilai(teks, haram=True)

    def builtin_baca_berkas(self, argumen, baris):
        """Baca berkas teks (relatif terhadap program). Isinya data dari
        luar: selalu haram sampai diverifikasi/dibersihkan."""
        nilai = self._satu_argumen("baca_berkas", argumen, baris)
        if not isinstance(nilai.isi, str):
            raise GalatTheOnes("baca_berkas() membutuhkan jalur teks", baris)
        if Path(nilai.isi).is_absolute():
            raise GalatTheOnes(
                "Jalur baca_berkas harus relatif terhadap program", baris)
        try:
            isi = (self.direktori / nilai.isi).read_text(encoding="utf-8")
        except OSError as galat:
            raise GalatTheOnes(
                f"Tidak bisa membaca berkas {nilai.isi}: {galat.strerror}",
                baris)
        return Nilai(isi, haram=True)

    # -- daftar & teks (v0.2) ---------------------------------------------------
    def _daftar(self, nama, nilai, baris):
        if not isinstance(nilai.isi, list):
            raise GalatTheOnes(f"{nama}() membutuhkan daftar", baris)
        return nilai

    def _teks(self, nama, nilai, baris):
        if not isinstance(nilai.isi, str):
            raise GalatTheOnes(f"{nama}() membutuhkan teks", baris)
        return nilai

    def builtin_tambah(self, argumen, baris):
        """tambah(daftar, nilai) -> daftar BARU (asli tidak diubah)."""
        if len(argumen) != 2:
            raise GalatTheOnes("tambah() membutuhkan tepat 2 argumen", baris)
        daftar = self._daftar("tambah", argumen[0], baris)
        nilai = argumen[1]
        return Nilai(daftar.isi + [nilai],
                     haram=daftar.haram or nilai.haram)

    def builtin_potong(self, argumen, baris):
        """potong(x, awal) / potong(x, awal, akhir) — irisan teks/daftar."""
        if len(argumen) not in (2, 3):
            raise GalatTheOnes("potong() membutuhkan 2 atau 3 argumen", baris)
        wadah = argumen[0]
        if not isinstance(wadah.isi, (str, list)):
            raise GalatTheOnes("potong() hanya untuk teks/daftar", baris)
        for batas in argumen[1:]:
            if not isinstance(batas.isi, (int, float)):
                raise GalatTheOnes("Batas potong() harus angka", baris)
        awal = int(argumen[1].isi)
        akhir = int(argumen[2].isi) if len(argumen) == 3 else None
        return Nilai(wadah.isi[awal:akhir],
                     haram=_gabung_haram(*argumen))

    def builtin_pisah(self, argumen, baris):
        """pisah(teks) / pisah(teks, pemisah) -> daftar teks."""
        if len(argumen) not in (1, 2):
            raise GalatTheOnes("pisah() membutuhkan 1 atau 2 argumen", baris)
        teks = self._teks("pisah", argumen[0], baris)
        pemisah = None
        if len(argumen) == 2:
            pemisah = self._teks("pisah", argumen[1], baris).isi
        haram = _gabung_haram(*argumen)
        bagian = teks.isi.split(pemisah) if pemisah else teks.isi.split()
        return Nilai([Nilai(b, haram=haram) for b in bagian], haram=haram)

    def builtin_gabung(self, argumen, baris):
        """gabung(daftar) / gabung(daftar, pemisah) -> teks."""
        if len(argumen) not in (1, 2):
            raise GalatTheOnes("gabung() membutuhkan 1 atau 2 argumen", baris)
        daftar = self._daftar("gabung", argumen[0], baris)
        pemisah = ""
        if len(argumen) == 2:
            pemisah = self._teks("gabung", argumen[1], baris).isi
        haram = _gabung_haram(*argumen, *daftar.isi)
        return Nilai(pemisah.join(format_nilai(e) for e in daftar.isi),
                     haram=haram)

    def builtin_huruf_besar(self, argumen, baris):
        nilai = self._teks("huruf_besar",
                           self._satu_argumen("huruf_besar", argumen, baris),
                           baris)
        return Nilai(nilai.isi.upper(), haram=nilai.haram)

    def builtin_huruf_kecil(self, argumen, baris):
        nilai = self._teks("huruf_kecil",
                           self._satu_argumen("huruf_kecil", argumen, baris),
                           baris)
        return Nilai(nilai.isi.lower(), haram=nilai.haram)

    def builtin_rapikan(self, argumen, baris):
        """rapikan(teks) — buang spasi di awal/akhir."""
        nilai = self._teks("rapikan",
                           self._satu_argumen("rapikan", argumen, baris),
                           baris)
        return Nilai(nilai.isi.strip(), haram=nilai.haram)

    def builtin_ganti(self, argumen, baris):
        """ganti(teks, lama, baru)."""
        if len(argumen) != 3:
            raise GalatTheOnes("ganti() membutuhkan tepat 3 argumen", baris)
        teks, lama, baru = (self._teks("ganti", a, baris) for a in argumen)
        return Nilai(teks.isi.replace(lama.isi, baru.isi),
                     haram=_gabung_haram(*argumen))

    def builtin_mengandung(self, argumen, baris):
        """mengandung(teks, bagian) / mengandung(daftar, nilai) -> benar/salah."""
        if len(argumen) != 2:
            raise GalatTheOnes("mengandung() membutuhkan tepat 2 argumen", baris)
        wadah, bagian = argumen
        if isinstance(wadah.isi, str):
            self._teks("mengandung", bagian, baris)
            return Nilai(bagian.isi in wadah.isi)
        if isinstance(wadah.isi, list):
            return Nilai(any(e.isi == bagian.isi for e in wadah.isi))
        raise GalatTheOnes("mengandung() hanya untuk teks/daftar", baris)

    def builtin_hisab_catat(self, argumen, baris):
        if len(argumen) != 1:
            raise GalatTheOnes("hisab.catat() membutuhkan tepat 1 argumen", baris)
        nilai = argumen[0]
        if nilai.haram:
            raise GalatTheOnes(
                "Data haram tidak boleh masuk catatan hisab. "
                "Bersihkan dulu dengan taubat()", baris)
        self.hisab.append(format_nilai(nilai))
        return Nilai(None)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def jalankan_sumber(sumber, direktori="."):
    token = lex(sumber)
    program = Parser(token).parse_program()
    Interpreter(direktori=direktori).jalankan(program)


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) == 2 else 2
    if argv[1] in ("-v", "--version"):
        print(f"THE ONES v{VERSI}")
        return 0
    try:
        with open(argv[1], encoding="utf-8") as berkas:
            sumber = berkas.read()
    except OSError as galat:
        print(f"Galat: tidak bisa membaca {argv[1]}: {galat.strerror}",
              file=sys.stderr)
        return 1
    try:
        jalankan_sumber(sumber, direktori=str(Path(argv[1]).resolve().parent))
    except GalatTheOnes as galat:
        print(f"Galat: {galat}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
