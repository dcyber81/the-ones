#!/usr/bin/env python3
"""
THE ONES — interpreter v0.3

Bahasa pemrograman berdasarkan Al-Qur'an, gagasan Miftahul Amin (Miftah).
Al-Qur'an adalah petunjuk bagi umat manusia sampai akhir zaman;
prinsip-prinsipnya diaplikasikan ke dalam pemrograman. Kesempurnaan
milik Al-Qur'an; implementasi ini usaha manusia yang bisa keliru dan
terus diperbaiki — ia bukan fatwa dan bukan pengganti ulama.

Penggunaan:
    python3 theones.py program.ones [argumen...]

Argumen sesudah nama program tersedia di dalam program lewat argumen()
(daftar teks berstatus haram — data dari luar, verifikasi dulu).
Interpreter THE ONES yang ditulis dalam THE ONES sendiri ada di
selfhost/theones.ones; berkas ini adalah runtime bootstrap-nya.
"""

import ast
import datetime
import gzip
import hashlib
import hmac
import html as _html
import http.client
import io
import ipaddress
import json
import math
import os
import difflib
import re
import socket
import ssl
import sys
import threading
import time
import urllib.parse
import warnings
from fractions import Fraction
from pathlib import Path

VERSI = "0.4.0"

# Batas ukuran nilai: batas langkah saja tidak cukup, karena satu
# pernyataan bisa menggandakan teks/daftar/angka berulang kali
# (x = x + x di dalam loop) sampai memori habis. Nilai yang
# melampaui batas ini dihentikan dengan GalatBatas, bukan OOM/hang.
BATAS_TEKS = 10_000_000       # karakter teks / hasil format
BATAS_DAFTAR = 2_000_000      # elemen daftar
BATAS_BIT_ANGKA = 1_000_000   # bit bilangan bulat/pecahan eksak


# ---------------------------------------------------------------------------
# Galat (error)
# ---------------------------------------------------------------------------

class GalatTheOnes(Exception):
    """Galat program THE ONES, dengan nomor baris bila diketahui.

    Pesan utama berbahasa Indonesia sederhana; `inggris` adalah padanan
    singkatnya (dwibahasa) dan `petunjuk` saran perbaikan bila ada."""

    def __init__(self, pesan, baris=None, inggris=None, petunjuk=None):
        self.pesan = pesan
        self.baris = baris
        self.inggris = inggris
        self.petunjuk = petunjuk
        super().__init__(pesan)

    def __str__(self):
        baris_teks = [f"Baris {self.baris}: {self.pesan}" if self.baris
                      else self.pesan]
        if self.inggris:
            letak = f"Line {self.baris}: " if self.baris else ""
            baris_teks.append(f"  EN: {letak}{self.inggris}")
        if self.petunjuk:
            baris_teks.append(f"  Petunjuk: {self.petunjuk}")
        return "\n".join(baris_teks)


class GalatBatas(GalatTheOnes):
    """Galat batas eksekusi (langkah/rekursi): menghentikan program
    dan TIDAK ditangkap tawakkal, supaya loop tak berujung tidak
    bisa menyembunyikan dirinya di dalam blok tawakkal.
    Lihat docs/spesifikasi-inti-1.0.md §5 dan §8."""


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
    dan tidak boleh mengalir ke konteks halal seperti ucap().
    `terverifikasi=True` hanya dipasang tabayyun(x, pemeriksa) setelah
    ayat pemeriksa menyatakan benar; hanya nilai haram yang
    terverifikasi yang boleh dibersihkan taubat(). Tidak ada jalan
    pintas relabel: halal() sudah dihapus. `luar=True` menandai data
    yang berasal dari luar program (berkas/argumen/masukan)."""

    __slots__ = ("isi", "haram", "terverifikasi", "luar")

    def __init__(self, isi, haram=False, terverifikasi=False, luar=False):
        self.isi = isi
        self.haram = haram
        self.terverifikasi = terverifikasi
        self.luar = luar

    def __repr__(self):
        tanda = " [haram]" if self.haram else ""
        return f"Nilai({self.isi!r}{tanda})"


def _turunan(isi, *sumber, haram=None):
    """Nilai hasil operasi: status haram/luar menular dari sumbernya,
    status terverifikasi TIDAK ikut (hasil transformasi harus
    diverifikasi ulang)."""
    if haram is None:
        haram = any(isinstance(n, Nilai) and n.haram for n in sumber)
    luar = any(isinstance(n, Nilai) and n.luar for n in sumber)
    return Nilai(isi, haram=haram, luar=luar)


class DaftarBeku(list):
    """Daftar amanah: isinya tidak bisa diubah lewat jalan mana pun,
    termasuk lewat alias (b = amanah_daftar; b[0] = x)."""

    def _tolak(self, *a, **k):
        raise GalatTheOnes(
            "Daftar ini adalah amanah (beku) dan isinya tidak boleh diubah",
            inggris="This list is an amanah (frozen trust) and cannot "
                    "be changed")
    __setitem__ = __delitem__ = append = extend = insert = remove = \
        pop = clear = sort = reverse = __iadd__ = __imul__ = _tolak


class KamusBeku(dict):
    """Kamus amanah: beku mendalam, alias pun tidak bisa mengubahnya."""

    def _tolak(self, *a, **k):
        raise GalatTheOnes(
            "Kamus ini adalah amanah (beku) dan isinya tidak boleh diubah",
            inggris="This dictionary is an amanah (frozen trust) and "
                    "cannot be changed")
    __setitem__ = __delitem__ = clear = pop = popitem = setdefault = \
        update = _tolak


def _bekukan(nilai, _memo=None):
    """Salinan mendalam yang beku dari sebuah Nilai (untuk amanah):
    daftar/kamus bersarang ikut beku; aslinya tidak ikut membeku.
    Sadar siklus (x[0] = x): memo id -> salinan beku, supaya struktur
    berputar dibekukan apa adanya, bukan rekursi tanpa akhir."""
    isi = nilai.isi
    if _memo is None:
        _memo = {}
    if isinstance(isi, (list, dict, ObjekNilai)):
        if id(isi) in _memo:
            isi = _memo[id(isi)]
            return Nilai(isi, haram=nilai.haram,
                         terverifikasi=nilai.terverifikasi,
                         luar=nilai.luar)
    if isinstance(isi, ObjekNilai):
        # Objek amanah: salinan dengan semua medan beku mendalam dan
        # penulisan medan ditolak; objek aslinya tidak ikut membeku.
        beku = ObjekNilai(isi.kelas, {}, beku=True)
        _memo[id(isi)] = beku
        beku.medan.update(
            {k: _bekukan(v, _memo) for k, v in isi.medan.items()})
        isi = beku
    elif isinstance(isi, list):
        beku = DaftarBeku()
        _memo[id(isi)] = beku
        list.extend(beku, (_bekukan(e, _memo)
                           if isinstance(e, Nilai) else Nilai(e)
                           for e in isi))
        isi = beku
    elif isinstance(isi, dict):
        beku = KamusBeku()
        _memo[id(isi)] = beku
        dict.update(beku, {k: _bekukan(v, _memo)
                           if isinstance(v, Nilai) else Nilai(v)
                           for k, v in isi.items()})
        isi = beku
    return Nilai(isi, haram=nilai.haram,
                 terverifikasi=nilai.terverifikasi, luar=nilai.luar)


class AyatNilai:
    """Ayat sebagai nilai (closure): parameter, badan, dan lingkungan
    tempat ia didefinisikan (variabel yang ditangkap bisa dibaca)."""

    __slots__ = ("nama", "parameter", "badan", "env", "baris")

    def __init__(self, nama, parameter, badan, env, baris):
        self.nama = nama
        self.parameter = parameter
        self.badan = badan
        self.env = env
        self.baris = baris


class KelasNilai:
    """Kelas sebagai nilai (v0.5): deklarasi medan (sebagian amanah)
    dan metode ayat yang menangkap lingkungan definisi kelas."""

    __slots__ = ("nama", "medan", "metode", "env", "baris")

    def __init__(self, nama, medan, metode, env, baris):
        self.nama = nama
        self.medan = medan      # [(nama, adalah_amanah), ...] berurutan
        self.metode = metode    # nama -> AyatNilai (parameter[0]=self)
        self.env = env
        self.baris = baris


class ObjekNilai:
    """Objek dari sebuah kelas: nilai medan-medan nya. Medan amanah
    dibekukan mendalam saat instansiasi dan tidak bisa ditulis ulang;
    `beku=True` (objek di dalam amanah) menolak semua penulisan."""

    __slots__ = ("kelas", "medan", "beku")

    def __init__(self, kelas, medan, beku=False):
        self.kelas = kelas
        self.medan = medan      # nama -> Nilai
        self.beku = beku


class MetodeTerikat:
    """Metode yang sudah terikat ke objeknya (obj.metode sebagai
    nilai, bisa diteruskan dan dipanggil kemudian)."""

    __slots__ = ("objek", "ayat")

    def __init__(self, objek, ayat):
        self.objek = objek      # Nilai berisi ObjekNilai
        self.ayat = ayat        # AyatNilai metode


def _gabung_haram(*nilai):
    return any(isinstance(n, Nilai) and n.haram for n in nilai)


def _teks_bilangan_bulat(n):
    try:
        return str(n)
    except ValueError:
        # Batas digit konversi int<->teks Python (4300 digit):
        # tampilkan sebagai galat anggun, bukan traceback.
        raise GalatTheOnes(
            "Angka terlalu besar untuk ditampilkan sebagai teks",
            inggris="Number too large to display as text",
            petunjuk="Periksa perhitungan yang menghasilkan angka "
                     "dengan ribuan digit")


def format_nilai(nilai, _terlihat=None, _anggaran=None):
    """Format nilai untuk ucap(). Sadar siklus (struktur berputar
    ditampilkan '[...]'/'{...}' seperti repr Python) dan beranggaran
    total BATAS_TEKS karakter, supaya memformat nilai raksasa tidak
    meledakkan memori."""
    if _terlihat is None:
        _terlihat = set()
    if _anggaran is None:
        _anggaran = [BATAS_TEKS]

    def pakai(teks):
        _anggaran[0] -= len(teks)
        if _anggaran[0] < 0:
            raise GalatBatas(
                "Nilai terlalu besar untuk ditampilkan "
                f"(melebihi {BATAS_TEKS} karakter)",
                inggris="Value too large to display")
        return teks

    isi = nilai.isi if isinstance(nilai, Nilai) else nilai
    if isi is True:
        return "benar"
    if isi is False:
        return "salah"
    if isi is None:
        return "kosong"
    if isinstance(isi, float) and isi.is_integer():
        return pakai(_teks_bilangan_bulat(int(isi)))
    if isinstance(isi, Fraction):
        # Pecahan eksak: 1/8 tetap "1/8", yang utuh tampil sebagai bilangan.
        if isi.denominator == 1:
            return pakai(_teks_bilangan_bulat(isi.numerator))
        return pakai(_teks_bilangan_bulat(isi.numerator) + "/"
                     + _teks_bilangan_bulat(isi.denominator))
    if isinstance(isi, int):
        return pakai(_teks_bilangan_bulat(isi))
    if isinstance(isi, str):
        return pakai(isi)
    if isinstance(isi, (list, dict, ObjekNilai)):
        if id(isi) in _terlihat:
            if isinstance(isi, list):
                return "[...]"
            if isinstance(isi, dict):
                return "{...}"
            return f"{isi.kelas.nama}(...)"
        _terlihat.add(id(isi))
        try:
            if isinstance(isi, list):
                return "[" + ", ".join(
                    format_nilai(x, _terlihat, _anggaran)
                    for x in isi) + "]"
            if isinstance(isi, dict):
                pasangan = ", ".join(
                    f"{pakai(repr(kunci))}: "
                    f"{format_nilai(v, _terlihat, _anggaran)}"
                    if isinstance(kunci, str)
                    else f"{pakai(format_nilai(kunci, _terlihat, _anggaran))}: "
                         f"{format_nilai(v, _terlihat, _anggaran)}"
                    for kunci, v in isi.items())
                return "{" + pasangan + "}"
            bagian = ", ".join(
                f"{nama}={format_nilai(isi.medan[nama], _terlihat, _anggaran)}"
                for nama, _ in isi.kelas.medan)
            return f"{isi.kelas.nama}({bagian})"
        finally:
            _terlihat.discard(id(isi))
    if isinstance(isi, KelasNilai):
        return f"<kelas {isi.nama}>"
    if isinstance(isi, MetodeTerikat):
        return f"<metode {isi.objek.isi.kelas.nama}.{isi.ayat.nama}>"
    if isinstance(isi, AyatNilai):
        return f"<ayat {isi.nama}>"
    return pakai(str(isi))


def kebenaran(nilai):
    isi = nilai.isi if isinstance(nilai, Nilai) else nilai
    if isi is None or isi is False:
        return False
    if isinstance(isi, (int, float, Fraction)) and isi == 0:
        return False
    if isinstance(isi, (str, list, dict)) and len(isi) == 0:
        return False
    return True


def _ke_bilangan_bulat(isi, baris, pesan):
    """int(isi) yang anggun: inf/nan adalah galat THE ONES, bukan
    OverflowError/ValueError Python."""
    if isinstance(isi, float) and not math.isfinite(isi):
        raise GalatTheOnes(pesan, baris,
                           inggris="A finite number is required here")
    return int(isi)


def _bit_angka(isi):
    if isinstance(isi, Fraction):
        return (isi.numerator.bit_length()
                + isi.denominator.bit_length())
    if isinstance(isi, int):
        return isi.bit_length()
    return 0


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

KATA_KUNCI = {
    "bismillah", "niat", "surah", "ayat", "jika", "maka", "selain",
    "ulangi", "kali", "selama", "dalam", "untuk", "setiap", "amanah",
    "kembali", "tawakkal", "jika_gagal", "berhenti", "lanjut", "benar",
    "salah", "dan", "atau", "tidak", "halal", "tafsir", "impor",
    "kelas", "medan",
}

_TOKEN_RE = re.compile(r"""
    (?P<spasi>[ \t]+)
  | (?P<angka>\d+(?:\.\d+)?)
  | (?P<teks>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')
  | (?P<nama>[A-Za-z_À-￿][A-Za-z0-9_À-￿]*)
  | (?P<op>==|!=|<=|>=|//|[-+*/%<>=(),:\[\].{}])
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
                if "." in teks:
                    nilai = float(teks)
                else:
                    try:
                        nilai = int(teks)
                    except ValueError:
                        raise GalatTheOnes(
                            "Angka terlalu panjang (ribuan digit); "
                            "ditolak", nomor,
                            inggris="Number literal too long")
                token.append(Token("ANGKA", nilai, nomor))
            elif jenis == "teks":
                try:
                    # Escape tak dikenal (mis. "\ ") bukan urusan
                    # pengguna program: jangan bocorkan SyntaxWarning
                    # Python ke stderr.
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", SyntaxWarning)
                        nilai = ast.literal_eval(teks)
                except (ValueError, SyntaxError):
                    raise GalatTheOnes("Teks (string) tidak valid", nomor)
                token.append(Token("TEKS", nilai, nomor))
            elif jenis == "nama":
                token.append(Token("NAMA", teks, nomor))
            else:
                if teks in ("(", "[", "{"):
                    kedalaman_kurung += 1
                elif teks in (")", "]", "}"):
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

    def _indeks_diikuti_samadengan(self):
        """Benar bila pola saat ini nama[...] = ... (penugasan indeks),
        bukan sekadar ekspresi nama[...]."""
        kedalaman = 0
        i = self.pos + 1
        while i < len(self.token):
            t = self.token[i]
            if t.jenis == "OP" and t.nilai in ("[", "(", "{"):
                kedalaman += 1
            elif t.jenis == "OP" and t.nilai in ("]", ")", "}"):
                kedalaman -= 1
                if kedalaman == 0:
                    berikut = self.token[i + 1] if i + 1 < len(self.token) else t
                    return berikut.jenis == "OP" and berikut.nilai == "="
            elif t.jenis in ("NEWLINE", "EOF"):
                return False
            i += 1
        return False

    # -- program -------------------------------------------------------------
    def parse_program(self):
        # bismillah wajib di baris pertama
        if not self.cocok_nama("bismillah"):
            t = self.lihat()
            raise GalatTheOnes(
                "Program harus dibuka dengan 'bismillah'", t.baris,
                inggris="A program must open with 'bismillah'",
                petunjuk="Tulis 'bismillah' sebagai baris pertama program")
        self.ambil()
        self.harap_newline()

        # niat wajib: amal dengan niat (hadis innamal a'malu binniyat,
        # muttafaq 'alaih — HR. Bukhari dan Muslim, dari Umar bin
        # Khattab; tanpa nomor hadis agar tidak mengarang rujukan).
        if not self.cocok_nama("niat"):
            t = self.lihat()
            raise GalatTheOnes(
                "Program tanpa niat tidak boleh berjalan. "
                "Tulis: niat: \"tujuan program\"", t.baris,
                inggris="A program without a declared intention (niat) "
                        "may not run",
                petunjuk="Tambahkan baris kedua: niat: \"tujuan program ini\"")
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

        if self.cocok_nama("kelas"):
            return self.parse_kelas()

        if self.cocok_nama("jika"):
            return self.parse_jika()

        if self.cocok_nama("ulangi"):
            return self.parse_ulangi()

        if self.cocok_nama("untuk"):
            return self.parse_untuk_setiap()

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

        # penugasan indeks: nama[kunci] = expr  (kamus/daftar)
        if (t.jenis == "NAMA" and self.lihat(1).jenis == "OP"
                and self.lihat(1).nilai == "["
                and self._indeks_diikuti_samadengan()):
            nama = self.ambil().nilai
            self.ambil()  # [
            kunci = self.parse_expr()
            self.harap_op("]", "Diharapkan ']' setelah kunci")
            self.harap_op("=")
            expr = self.parse_expr()
            self.harap_newline()
            return ("tugas_indeks", t.baris, nama, kunci, expr)

        # penugasan medan objek: nama.medan = expr
        if (t.jenis == "NAMA"
                and self.lihat(1).jenis == "OP" and self.lihat(1).nilai == "."
                and self.lihat(2).jenis == "NAMA"
                and self.lihat(3).jenis == "OP"
                and self.lihat(3).nilai == "="):
            nama = self.ambil().nilai
            self.ambil()  # .
            medan = self.ambil().nilai
            self.ambil()  # =
            expr = self.parse_expr()
            self.harap_newline()
            return ("tugas_medan", t.baris, nama, medan, expr)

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

    def parse_kelas(self):
        """kelas Nama:  (v0.5, objek amanah)
               medan x
               amanah medan y
               ayat metode(self, ...):
                   ...
        Instansiasi Nama(...) posisional sesuai urutan medan."""
        baris = self.harap_nama("kelas").baris
        nama = self.harap_nama(
            pesan="Setelah 'kelas' diharapkan nama kelas").nilai
        self.harap_op(":", "Setelah nama kelas diharapkan ':'")
        self.harap_newline()
        t = self.lihat()
        if t.jenis != "INDENT":
            raise GalatTheOnes(
                "Diharapkan blok menjorok (indentasi) isi kelas", t.baris)
        self.ambil()
        medan = []
        metode = []
        terlihat = set()
        while self.lihat().jenis not in ("DEDENT", "EOF"):
            t = self.lihat()
            amanah_medan = False
            if self.cocok_nama("amanah"):
                self.ambil()
                amanah_medan = True
                t = self.lihat()
            if self.cocok_nama("medan"):
                baris_medan = self.ambil().baris
                nama_medan = self.harap_nama(
                    pesan="Setelah 'medan' diharapkan nama medan").nilai
                self.harap_newline()
                if nama_medan in terlihat:
                    raise GalatTheOnes(
                        f"Nama '{nama_medan}' dipakai dua kali di kelas "
                        f"{nama}", baris_medan)
                terlihat.add(nama_medan)
                medan.append((nama_medan, amanah_medan))
            elif not amanah_medan and self.cocok_nama("ayat"):
                _, baris_m, nama_m, parameter, badan = self.parse_ayat()
                if not parameter:
                    raise GalatTheOnes(
                        f"Metode '{nama_m}' harus menerima objeknya "
                        "sebagai parameter pertama, mis. "
                        f"ayat {nama_m}(self):", baris_m,
                        inggris=f"Method '{nama_m}' must take the "
                                "object as its first parameter (self)")
                if nama_m in terlihat:
                    raise GalatTheOnes(
                        f"Nama '{nama_m}' dipakai dua kali di kelas "
                        f"{nama}", baris_m)
                terlihat.add(nama_m)
                metode.append((nama_m, parameter, badan, baris_m))
            else:
                raise GalatTheOnes(
                    "Di dalam kelas hanya boleh 'medan x', "
                    "'amanah medan x', atau 'ayat metode(self, ...)'; "
                    f"ditemukan {t.nilai!r}", t.baris,
                    inggris="Inside a kelas only 'medan x', "
                            "'amanah medan x', or "
                            "'ayat metode(self, ...)' are allowed")
        if self.lihat().jenis == "DEDENT":
            self.ambil()
        if not medan and not metode:
            raise GalatTheOnes(f"Kelas {nama} kosong", baris)
        return ("kelas", baris, nama, medan, metode)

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

    def parse_untuk_setiap(self):
        # untuk setiap item dalam daftar/kamus/teks:
        baris = self.harap_nama("untuk").baris
        self.harap_nama("setiap",
                        "Setelah 'untuk' diharapkan 'setiap', mis. "
                        "'untuk setiap item dalam daftar:'")
        nama = self.harap_nama(
            pesan="Setelah 'untuk setiap' diharapkan nama variabel").nilai
        self.harap_nama("dalam",
                        "Setelah nama variabel diharapkan 'dalam'")
        wadah = self.parse_expr()
        self.harap_op(":", "Setelah 'untuk setiap ... dalam ...' diharapkan ':'")
        self.harap_newline()
        return ("ulangi_dalam", baris, nama, wadah, self.parse_blok())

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
        if self.cocok_op("{"):
            baris = self.ambil().baris
            pasangan = []
            if not self.cocok_op("}"):
                while True:
                    kunci = self.parse_expr()
                    self.harap_op(":", "Di dalam kamus, kunci dan nilai "
                                        "dipisah ':', mis. {\"nama\": \"Fatimah\"}")
                    nilai = self.parse_expr()
                    pasangan.append((kunci, nilai))
                    if self.cocok_op(","):
                        self.ambil()
                        if self.cocok_op("}"):
                            break
                        continue
                    break
            self.harap_op("}", "Diharapkan '}' setelah kamus")
            return ("kamus", baris, pasangan)
        raise GalatTheOnes(
            f"Ekspresi tidak dikenal: {t.nilai!r}", t.baris,
            inggris=f"Unknown expression: {t.nilai!r}",
            petunjuk="Periksa ejaan dan tanda baca di baris ini")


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

    def semua_nama(self):
        nama = set(self.variabel)
        if self.induk is not None:
            nama |= self.induk.semua_nama()
        return nama

    def tetapkan(self, nama, nilai, baris, amanah=False):
        ada = self.cari(nama)
        if ada is not None and ada[1]:
            raise GalatTheOnes(
                f"'{nama}' adalah amanah dan tidak boleh diubah", baris,
                inggris=f"'{nama}' is an amanah (trust) and cannot "
                        "be changed",
                petunjuk="Kalau memang harus berubah, pakai variabel "
                         "biasa tanpa kata 'amanah'")
        if amanah and nama in self.variabel:
            raise GalatTheOnes(f"'{nama}' sudah dideklarasikan", baris)
        self.variabel[nama] = (nilai, amanah)


class Interpreter:
    def __init__(self, direktori=".", argumen=None, izin=None):
        self.ayat = {}          # nama -> (parameter, isi, baris)
        self.hisab = []         # jejak audit: daftar dict berantai hash
        self.global_env = Lingkungan()
        # Direktori program yang sedang berjalan: acuan impor & baca_berkas.
        self.direktori = Path(direktori).resolve()
        # Sandbox: berkas hanya boleh diakses di dalam pohon direktori
        # program, atau pohon yang diberikan pengguna secara eksplisit
        # lewat argumen baris perintah (izin).
        self.akar_program = self.direktori
        self.izin = [Path(i).resolve() for i in (izin or [])]
        self.diimpor = set()    # jalur absolut berkas yang sudah diimpor
        # Argumen baris perintah sesudah nama program (untuk argumen()).
        self.argumen_program = list(argumen or [])
        # Hisab persisten: log append-only berantai hash di folder
        # program (atau THEONES_HISAB_LOG). Rantai dilanjutkan dari
        # entri terakhir yang sudah ada.
        jalur_log = os.environ.get("THEONES_HISAB_LOG")
        self.hisab_log = (Path(jalur_log) if jalur_log
                          else self.akar_program / "hisab.log")
        # Kunci HMAC hisab (v0.5): THEONES_HISAB_KEY, atau berkas
        # THEONES_HISAB_KEY_FILE, atau hisab.key di samping log.
        # Amanah: kunci tidak pernah dicetak/ditulis ke log.
        self._hisab_kunci = self._muat_kunci_hisab()
        self._hisab_terakhir = self._baca_hash_terakhir()
        self._hisab_galat = None
        # Batas eksekusi (spesifikasi inti §8): program yang melampaui
        # batas berhenti dengan galat jelas, bukan hang/crash.
        # THEONES_BATAS_LANGKAH / THEONES_BATAS_REKURSI, 0 = tanpa batas.
        self._batas_langkah = self._batas_dari_env(
            "THEONES_BATAS_LANGKAH", 100_000_000)
        self._batas_rekursi = self._batas_dari_env(
            "THEONES_BATAS_REKURSI", 10_000)
        self._langkah = 0
        self._kedalaman_ayat = 0

    @staticmethod
    def _batas_dari_env(nama, bawaan):
        mentah = os.environ.get(nama)
        if mentah is None:
            return bawaan
        try:
            nilai = int(mentah)
        except ValueError:
            return bawaan
        return nilai if nilai > 0 else None

    def _muat_kunci_hisab(self):
        kunci = os.environ.get("THEONES_HISAB_KEY")
        if kunci:
            return kunci.encode("utf-8")
        berkas_kunci = os.environ.get("THEONES_HISAB_KEY_FILE")
        calon = (Path(berkas_kunci) if berkas_kunci
                 else self.hisab_log.parent / "hisab.key")
        try:
            isi = calon.read_bytes().strip()
        except OSError:
            return None
        return isi or None

    # -- sandbox berkas -------------------------------------------------------
    def _jalur_aman(self, jalur, baris, untuk_tulis=False):
        """Selesaikan jalur relatif thd. direktori berjalan dan tolak
        yang keluar dari sandbox (../, symlink keluar, absolut)."""
        if "\x00" in jalur:
            raise GalatTheOnes("Jalur berkas tidak valid", baris)
        if Path(jalur).is_absolute():
            raise GalatTheOnes(
                "Jalur berkas harus relatif terhadap program", baris,
                inggris="File paths must be relative to the program")
        tujuan = (self.direktori / jalur).resolve()
        akar = [self.akar_program] if untuk_tulis else \
            [self.akar_program, *self.izin]
        for a in akar:
            if tujuan == a or a in tujuan.parents:
                return tujuan
        raise GalatTheOnes(
            f"Jalur {jalur!r} keluar dari folder program (sandbox); "
            "ditolak", baris,
            inggris=f"Path {jalur!r} escapes the program folder "
                    "(sandbox); refused",
            petunjuk="Berkas hanya boleh di dalam pohon folder program, "
                     "atau diberikan eksplisit lewat argumen baris "
                     "perintah oleh pengguna")

    # -- hisab persisten berantai hash -----------------------------------------
    def _baca_hash_terakhir(self):
        try:
            baris_terakhir = None
            with open(self.hisab_log, encoding="utf-8") as f:
                for baris in f:
                    if baris.strip():
                        baris_terakhir = baris
            if baris_terakhir:
                return json.loads(baris_terakhir).get("hash", "0" * 64)
        except (OSError, ValueError):
            pass
        return "0" * 64

    @staticmethod
    def _hash_hisab(sebelum, waktu, catatan):
        return hashlib.sha256(
            f"{sebelum}|{waktu}|{catatan}".encode(
                "utf-8", "surrogatepass")).hexdigest()

    def _tanda_hisab(self, kepala_rantai):
        """HMAC-SHA256 atas kepala rantai (hash entri ini, yang
        sendiri mengikat seluruh rantai sebelumnya)."""
        return hmac.new(self._hisab_kunci,
                        f"hisab:{kepala_rantai}".encode("utf-8"),
                        hashlib.sha256).hexdigest()

    def _catat_hisab(self, catatan):
        waktu = datetime.datetime.now().astimezone().isoformat(
            timespec="seconds")
        sebelum = self._hisab_terakhir
        h = self._hash_hisab(sebelum, waktu, catatan)
        entri = {"waktu": waktu, "catatan": catatan,
                 "sebelum": sebelum, "hash": h}
        if self._hisab_kunci:
            entri["tanda"] = self._tanda_hisab(h)
        self.hisab.append(entri)
        self._hisab_terakhir = h
        try:
            with open(self.hisab_log, "a", encoding="utf-8") as f:
                f.write(json.dumps(entri, ensure_ascii=False) + "\n")
        except (OSError, UnicodeEncodeError) as galat:
            self._hisab_galat = getattr(galat, "strerror", None) \
                or "catatan tidak bisa ditulis sebagai UTF-8"

    def _verifikasi_hisab(self):
        """Periksa rantai hash log hisab persisten: benar bila utuh.

        Bila kunci HMAC tersedia, SETIAP entri juga wajib bertanda
        tangan sah — entri tanpa tanda (mis. ditulis ulang penyerang
        tanpa kunci, atau log lama sebelum kunci dipasang) gagal.
        Tanpa kunci hanya rantai yang diperiksa (tamper-evident
        saja; tanda yang ada tidak bisa dinilai)."""
        sebelum = "0" * 64
        try:
            with open(self.hisab_log, encoding="utf-8") as f:
                for baris in f:
                    if not baris.strip():
                        continue
                    entri = json.loads(baris)
                    if entri.get("sebelum") != sebelum:
                        return False
                    if entri.get("hash") != self._hash_hisab(
                            sebelum, entri.get("waktu", ""),
                            entri.get("catatan", "")):
                        return False
                    if self._hisab_kunci:
                        tanda = entri.get("tanda")
                        if not isinstance(tanda, str) or \
                                not hmac.compare_digest(
                                    tanda,
                                    self._tanda_hisab(entri["hash"])):
                            return False
                    sebelum = entri["hash"]
        except (OSError, ValueError, KeyError, TypeError):
            return False
        return True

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
        try:
            # Jalankan pernyataan tingkat surah (di luar ayat).
            for _, _, _, isi in surah_list:
                for pernyataan in isi:
                    self.eksekusi(pernyataan, self.global_env)
            # Panggil ayat utama bila ada.
            if "utama" in self.ayat:
                self.panggil_ayat("utama", [], None)
        except _Kembali:
            raise GalatTheOnes(
                "'kembali' hanya boleh di dalam ayat",
                inggris="'kembali' (return) is only allowed "
                        "inside an ayat")
        except (_Berhenti, _Lanjut):
            raise GalatTheOnes(
                "'berhenti'/'lanjut' hanya boleh di dalam perulangan",
                inggris="'berhenti'/'lanjut' are only allowed "
                        "inside a loop")
        finally:
            # Hisab selalu tercatat dan dicetak — termasuk saat program
            # gagal di tengah jalan. Catatan tidak ikut hilang bersama
            # kegagalannya (prinsip hisab, QS. Al-Isra' 17:14).
            if self.hisab:
                print("=== HISAB ===")
                for i, entri in enumerate(self.hisab, start=1):
                    print(f"{i}. {entri['catatan']} "
                          f"[{entri['waktu']} #{entri['hash'][:12]}]")
                if self._hisab_galat:
                    print(f"(hisab tidak bisa ditulis ke "
                          f"{self.hisab_log}: {self._hisab_galat})")

    def eksekusi_impor(self, jalur, baris):
        """impor "modul.ones" — muat surah lain: ayat-ayatnya didaftarkan,
        pernyataan tingkat surahnya dijalankan, ayat 'utama' modul TIDAK
        dipanggil (itu titik masuk program utama saja). Impor berputar
        dan nama ayat yang bentrok ditolak."""
        # Impor adalah KODE yang dipilih penulis program (seperti
        # impor pustaka ../pustaka/...), bukan data: jalurnya cukup
        # relatif. Sandbox berlaku untuk baca/tulis DATA berkas.
        if "\x00" in jalur:
            raise GalatTheOnes("Jalur impor tidak valid", baris)
        if Path(jalur).is_absolute():
            raise GalatTheOnes(
                "Jalur impor harus relatif terhadap program", baris)
        berkas = (self.direktori / jalur).resolve()
        if str(berkas) in self.diimpor:
            raise GalatTheOnes(
                f"Impor berputar/berulang: {jalur}", baris)
        try:
            sumber = berkas.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise GalatTheOnes(
                f"Tidak bisa mengimpor {jalur}: bukan teks UTF-8 "
                "yang sah", baris)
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
                    if pernyataan[0] == "ayat" and pernyataan[2] == "utama":
                        continue
                    self.eksekusi(pernyataan, self.global_env)
        except (_Kembali, _Berhenti, _Lanjut):
            raise GalatTheOnes(
                "'kembali'/'berhenti'/'lanjut' di tingkat surah "
                f"modul impor {jalur} tidak boleh", baris)
        finally:
            self.direktori = direktori_lama

    # -- pernyataan -----------------------------------------------------------
    def eksekusi_blok(self, blok, env):
        for pernyataan in blok:
            self.eksekusi(pernyataan, env)

    def _hitung_langkah(self, baris):
        self._langkah += 1
        if (self._batas_langkah is not None
                and self._langkah > self._batas_langkah):
            raise GalatBatas(
                f"Batas langkah eksekusi terlampaui "
                f"({self._batas_langkah} pernyataan); program "
                "dihentikan agar tidak berjalan tanpa akhir", baris,
                inggris="Execution step limit exceeded; program "
                        "stopped to avoid running forever",
                petunjuk="Periksa loop yang tidak pernah berhenti; "
                         "batas dapat diatur lewat "
                         "THEONES_BATAS_LANGKAH")

    def eksekusi(self, node, env):
        jenis = node[0]
        baris = node[1]
        self._hitung_langkah(baris)

        if jenis == "ayat":
            # Ayat sebagai nilai (closure): ikat namanya di lingkungan
            # saat ini dengan lingkungan tangkapan, supaya bisa
            # diteruskan sebagai argumen (mis. pemeriksa tabayyun)
            # dan membaca variabel dari tempat ia didefinisikan.
            _, _, nama, parameter, badan = node
            env.variabel[nama] = (
                Nilai(AyatNilai(nama, parameter, badan, env, baris)),
                False)
            return
        if jenis == "kelas":
            _, _, nama, medan, metode = node
            kelas = KelasNilai(
                nama, medan,
                {nama_m: AyatNilai(nama_m, parameter, badan, env,
                                   baris_m)
                 for nama_m, parameter, badan, baris_m in metode},
                env, baris)
            env.variabel[nama] = (Nilai(kelas), False)
            return
        if jenis == "tugas_medan":
            _, _, nama, medan, expr = node
            ada = env.cari(nama)
            if ada is None:
                raise GalatTheOnes(
                    f"Variabel '{nama}' belum dideklarasikan", baris,
                    inggris=f"Variable '{nama}' is not declared yet")
            objek = ada[0].isi
            if not isinstance(objek, ObjekNilai):
                raise GalatTheOnes(
                    f"'{nama}' bukan objek kelas, tidak punya medan "
                    f"'{medan}'", baris,
                    inggris=f"'{nama}' is not a class object and has "
                            f"no field '{medan}'")
            deklarasi = dict(objek.kelas.medan)
            if medan not in deklarasi:
                raise GalatTheOnes(
                    f"Kelas {objek.kelas.nama} tidak punya medan "
                    f"'{medan}'", baris,
                    inggris=f"Class {objek.kelas.nama} has no field "
                            f"'{medan}'",
                    petunjuk="Medan yang ada: " + ", ".join(
                        n for n, _ in objek.kelas.medan))
            if objek.beku:
                raise GalatTheOnes(
                    f"Objek {objek.kelas.nama} ini adalah amanah "
                    "(beku) dan medannya tidak boleh diubah", baris,
                    inggris="This object is a frozen amanah; its "
                            "fields cannot be changed")
            if deklarasi[medan]:
                raise GalatTheOnes(
                    f"Medan '{medan}' adalah amanah dan tidak boleh "
                    "diubah", baris,
                    inggris=f"Field '{medan}' is an amanah (trust) "
                            "and cannot be changed")
            nilai = self.nilai_expr(expr, env)
            objek.medan[medan] = nilai
            ada[0].haram = ada[0].haram or nilai.haram
            ada[0].luar = ada[0].luar or nilai.luar
            return
        if jenis == "impor":
            self.eksekusi_impor(node[2], baris)
            return
        if jenis == "tugas":
            _, _, nama, expr = node
            env.tetapkan(nama, self.nilai_expr(expr, env), baris)
            return
        if jenis == "tugas_indeks":
            _, _, nama, kunci_expr, expr = node
            ada = env.cari(nama)
            if ada is None:
                raise GalatTheOnes(
                    f"Variabel '{nama}' belum dideklarasikan", baris,
                    inggris=f"Variable '{nama}' is not declared yet",
                    petunjuk=f"Buat dulu, mis. {nama} = {{}} untuk kamus "
                             f"atau {nama} = [] untuk daftar")
            wadah, adalah_amanah = ada
            if isinstance(wadah.isi, (DaftarBeku, KamusBeku)):
                raise GalatTheOnes(
                    f"Isi '{nama}' adalah amanah beku dan tidak boleh "
                    "diubah, termasuk lewat alias", baris,
                    inggris=f"'{nama}' holds a frozen amanah and cannot "
                            "be changed, not even through an alias")
            if adalah_amanah:
                raise GalatTheOnes(
                    f"'{nama}' adalah amanah dan isinya tidak boleh diubah",
                    baris,
                    inggris=f"'{nama}' is an amanah (trust) and cannot "
                            "be changed")
            kunci = self.nilai_expr(kunci_expr, env)
            nilai = self.nilai_expr(expr, env)
            if isinstance(wadah.isi, dict):
                if not isinstance(kunci.isi, (str, int, float, bool)):
                    raise GalatTheOnes(
                        "Kunci kamus harus teks atau angka", baris)
                wadah.isi[kunci.isi] = nilai
                wadah.haram = wadah.haram or nilai.haram or kunci.haram
                return
            if isinstance(wadah.isi, list):
                if not isinstance(kunci.isi, (int, float)):
                    raise GalatTheOnes("Indeks daftar harus angka", baris)
                indeks = _ke_bilangan_bulat(
                    kunci.isi, baris,
                    "Indeks daftar harus angka hingga")
                try:
                    wadah.isi[indeks] = nilai
                except IndexError:
                    raise GalatTheOnes(
                        "Indeks di luar jangkauan daftar", baris,
                        petunjuk="Pakai tambah(daftar, nilai) untuk "
                                 "menambah di akhir")
                wadah.haram = wadah.haram or nilai.haram
                return
            raise GalatTheOnes(
                f"'{nama}' bukan kamus/daftar, tidak bisa diisi per kunci",
                baris)
            return
        if jenis == "amanah":
            _, _, nama, expr, wajib_halal = node
            nilai = self.nilai_expr(expr, env)
            if wajib_halal and nilai.haram:
                raise GalatTheOnes(
                    f"Data haram tidak boleh masuk amanah halal '{nama}'. "
                    "Verifikasi dengan tabayyun(x, pemeriksa) lalu "
                    "bersihkan dengan taubat()", baris)
            # Beku mendalam: daftar/kamus bersarang tidak bisa diubah
            # lewat alias mana pun sesudah ini.
            env.tetapkan(nama, _bekukan(nilai), baris, amanah=True)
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
            for _ in range(_ke_bilangan_bulat(
                    jumlah.isi, baris,
                    "'ulangi ... kali' membutuhkan angka hingga")):
                self._hitung_langkah(baris)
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
                self._hitung_langkah(baris)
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
            if isinstance(daftar.isi, list):
                elemen_list = daftar.isi
            elif isinstance(daftar.isi, dict):
                # Iterasi kamus menghasilkan kunci-kuncinya.
                elemen_list = [_turunan(k, daftar)
                               for k in daftar.isi]
            elif isinstance(daftar.isi, str):
                elemen_list = [_turunan(h, daftar)
                               for h in daftar.isi]
            else:
                raise GalatTheOnes(
                    "'untuk setiap ... dalam ...' membutuhkan "
                    "daftar, kamus, atau teks", baris,
                    inggris="'untuk setiap ... dalam ...' (for each) "
                            "needs a list, dictionary, or text")
            for elemen in elemen_list:
                self._hitung_langkah(baris)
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
            except GalatBatas:
                # Batas langkah/rekursi menghentikan program;
                # tawakkal tidak boleh menyembunyikannya.
                raise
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
            return _turunan(elemen, *elemen)
        if jenis == "kamus":
            isi = {}
            haram = False
            luar = False
            for kunci_node, nilai_node in node[2]:
                kunci = self.nilai_expr(kunci_node, env)
                if not isinstance(kunci.isi, (str, int, float, bool)):
                    raise GalatTheOnes(
                        "Kunci kamus harus teks atau angka", baris,
                        inggris="Dictionary keys must be text or numbers")
                nilai = self.nilai_expr(nilai_node, env)
                isi[kunci.isi] = nilai
                haram = haram or kunci.haram or nilai.haram
                luar = luar or kunci.luar or nilai.luar
            return Nilai(isi, haram=haram, luar=luar)
        if jenis == "nama":
            nama = node[2]
            ada = env.cari(nama)
            if ada is None and nama in self.ayat:
                parameter, badan, baris_def = self.ayat[nama]
                return Nilai(AyatNilai(nama, parameter, badan,
                                       self.global_env, baris_def))
            if ada is None:
                mirip = difflib.get_close_matches(
                    nama, sorted(env.semua_nama()), n=1, cutoff=0.6)
                petunjuk = (f"Maksudmu '{mirip[0]}'? Periksa ejaannya"
                            if mirip else
                            f"Buat dulu variabelnya, mis. {nama} = ...")
                raise GalatTheOnes(
                    f"Variabel '{nama}' belum dideklarasikan", baris,
                    inggris=f"Variable '{nama}' is not declared yet",
                    petunjuk=petunjuk)
            return ada[0]
        if jenis == "tidak":
            return Nilai(not kebenaran(self.nilai_expr(node[2], env)))
        if jenis == "negatif":
            nilai = self.nilai_expr(node[2], env)
            if not isinstance(nilai.isi, (int, float, Fraction)):
                raise GalatTheOnes("Tanda '-' hanya untuk angka", baris)
            return _turunan(-nilai.isi, nilai)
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
            if isinstance(wadah.isi, dict):
                try:
                    ada_kunci = indeks.isi in wadah.isi
                except TypeError:
                    raise GalatTheOnes(
                        "Kunci kamus harus teks atau angka", baris)
                if not ada_kunci:
                    mirip = []
                    if isinstance(indeks.isi, str):
                        mirip = difflib.get_close_matches(
                            indeks.isi,
                            [k for k in wadah.isi if isinstance(k, str)],
                            n=1, cutoff=0.6)
                    raise GalatTheOnes(
                        f"Kunci {indeks.isi!r} tidak ada di kamus ini",
                        baris,
                        inggris=f"Key {indeks.isi!r} is not in this "
                                "dictionary",
                        petunjuk=(f"Maksudmu kunci '{mirip[0]}'?"
                                  if mirip else
                                  "Periksa kunci yang ada dengan "
                                  "kunci(kamus)"))
                elemen = wadah.isi[indeks.isi]
                # Identitas dipertahankan agar tabayyun(x, pemeriksa)
                # pada elemen membuka taubat elemen yang sama.
                elemen.haram = elemen.haram or wadah.haram or indeks.haram
                elemen.luar = elemen.luar or wadah.luar or indeks.luar
                return elemen
            if not isinstance(wadah.isi, (list, str)):
                raise GalatTheOnes(
                    "Hanya daftar/teks/kamus yang bisa diindeks", baris)
            if not isinstance(indeks.isi, (int, float)):
                raise GalatTheOnes("Indeks harus angka", baris)
            try:
                elemen = wadah.isi[_ke_bilangan_bulat(
                    indeks.isi, baris, "Indeks harus angka hingga")]
            except IndexError:
                raise GalatTheOnes(
                    "Indeks di luar jangkauan", baris,
                    inggris="Index out of range",
                    petunjuk="Indeks mulai dari 0; periksa panjang() "
                             "daftar/teksnya")
            if isinstance(elemen, Nilai):
                elemen.haram = elemen.haram or wadah.haram
                elemen.luar = elemen.luar or wadah.luar
                return elemen
            return _turunan(elemen, wadah)
        if jenis == "atribut":
            _, _, objek_node, atribut = node
            # Atribut bawaan: hisab.catat / hisab.verifikasi
            if objek_node[0] == "nama" and objek_node[2] == "hisab" and atribut == "catat":
                return Nilai(("__hisab_catat__",))
            if objek_node[0] == "nama" and objek_node[2] == "hisab" and atribut == "verifikasi":
                return Nilai(("__hisab_verifikasi__",))
            objek = self.nilai_expr(objek_node, env)
            if isinstance(objek.isi, ObjekNilai):
                if atribut in objek.isi.medan:
                    elemen = objek.isi.medan[atribut]
                    elemen.haram = elemen.haram or objek.haram
                    elemen.luar = elemen.luar or objek.luar
                    return elemen
                if atribut in objek.isi.kelas.metode:
                    return Nilai(MetodeTerikat(
                        objek, objek.isi.kelas.metode[atribut]),
                        haram=objek.haram, luar=objek.luar)
                raise GalatTheOnes(
                    f"Kelas {objek.isi.kelas.nama} tidak punya medan/"
                    f"metode '{atribut}'", baris,
                    inggris=f"Class {objek.isi.kelas.nama} has no "
                            f"field/method '{atribut}'",
                    petunjuk="Medan: " + ", ".join(
                        n for n, _ in objek.isi.kelas.medan)
                    + "; metode: " + ", ".join(
                        objek.isi.kelas.metode))
            raise GalatTheOnes(f"Atribut '{atribut}' tidak dikenal", baris)
        if jenis == "panggil":
            return self.panggil(node, env)
        raise GalatTheOnes(f"Ekspresi tidak dikenal: {jenis}", baris)

    def hitung(self, op, kiri, kanan, baris):
        a, b = kiri.isi, kanan.isi
        haram = kiri.haram or kanan.haram
        if op == "+" and (isinstance(a, str) or isinstance(b, str)):
            teks_kiri = format_nilai(kiri)
            teks_kanan = format_nilai(kanan)
            if len(teks_kiri) + len(teks_kanan) > BATAS_TEKS:
                raise GalatBatas(
                    "Teks hasil penggabungan terlalu besar "
                    f"(melebihi {BATAS_TEKS} karakter)", baris,
                    inggris="Concatenated text too large")
            return _turunan(teks_kiri + teks_kanan, kiri, kanan)
        if op == "+" and isinstance(a, list) and isinstance(b, list):
            if len(a) + len(b) > BATAS_DAFTAR:
                raise GalatBatas(
                    "Daftar hasil penggabungan terlalu besar "
                    f"(melebihi {BATAS_DAFTAR} elemen)", baris,
                    inggris="Concatenated list too large")
            return _turunan(list(a) + list(b), kiri, kanan)
        if not isinstance(a, (int, float, Fraction)) or \
                not isinstance(b, (int, float, Fraction)):
            raise GalatTheOnes(
                f"Operator '{op}' membutuhkan angka", baris,
                inggris=f"Operator '{op}' needs numbers")
        if op == "*" and _bit_angka(a) + _bit_angka(b) \
                > BATAS_BIT_ANGKA:
            # Periksa SEBELUM mengalikan: perkalian angka raksasa
            # yang berulang (x = x * x) tidak boleh menghabiskan
            # waktu/memori sebelum batas langkah sempat bekerja.
            raise GalatBatas(
                "Angka hasil perkalian terlalu besar", baris,
                inggris="Multiplication result too large")
        try:
            if op == "/" and isinstance(a, (int, Fraction)) and \
                    isinstance(b, (int, Fraction)):
                # Pembagian bilangan bulat/pecahan tetap EKSAK:
                # 1/8 adalah pecahan 1/8, bukan 0.125 yang kira-kira.
                # (Desimal hanya muncul bila salah satu operand desimal,
                # atau lewat desimal(x) secara sadar.)
                hasil = Fraction(a, b)
            elif op == "+":
                hasil = a + b
            elif op == "-":
                hasil = a - b
            elif op == "*":
                hasil = a * b
            elif op == "/":
                hasil = a / b
            elif op == "//":
                hasil = a // b
            else:  # "%"
                hasil = a % b
        except ZeroDivisionError:
            raise GalatTheOnes(
                "Pembagian dengan nol", baris,
                inggris="Division by zero",
                petunjuk="Periksa penyebutnya; nol tidak bisa jadi pembagi")
        except OverflowError:
            raise GalatTheOnes(
                "Angka terlalu besar untuk dihitung", baris,
                inggris="Number too large to compute")
        if _bit_angka(hasil) > BATAS_BIT_ANGKA:
            raise GalatBatas(
                "Angka hasil perhitungan terlalu besar", baris,
                inggris="Computed number too large")
        return _turunan(hasil, kiri, kanan)

    # -- pemanggilan -----------------------------------------------------------
    def panggil(self, node, env):
        _, baris, fungsi_node, argumen_node = node
        argumen = [self.nilai_expr(a, env) for a in argumen_node]

        # hisab.catat(...)
        if fungsi_node[0] == "atribut":
            penanda = self.nilai_expr(fungsi_node, env)
            if penanda.isi == ("__hisab_catat__",):
                return self.builtin_hisab_catat(argumen, baris)
            if penanda.isi == ("__hisab_verifikasi__",):
                if argumen:
                    raise GalatTheOnes(
                        "hisab.verifikasi() tidak membutuhkan argumen",
                        baris)
                return Nilai(self._verifikasi_hisab())
            if isinstance(penanda.isi, MetodeTerikat):
                return self.panggil_closure(
                    penanda.isi.ayat,
                    [penanda.isi.objek, *argumen], baris)
            raise GalatTheOnes(
                "Hanya ayat/metode/fungsi bawaan yang bisa dipanggil",
                baris)

        if fungsi_node[0] == "nama" and fungsi_node[2] == "halal":
            raise GalatTheOnes(
                "halal() sudah dihapus: tidak ada relabel satu baris. "
                "Satu-satunya jalan haram menjadi halal adalah "
                "tabayyun(x, pemeriksa) lalu taubat(x)", baris,
                inggris="halal() was removed: no one-line relabeling. "
                        "Verify with tabayyun(x, pemeriksa), then "
                        "taubat(x)")
        if fungsi_node[0] != "nama":
            fungsi = self.nilai_expr(fungsi_node, env)
            if isinstance(fungsi.isi, AyatNilai):
                return self.panggil_closure(fungsi.isi, argumen, baris)
            if isinstance(fungsi.isi, MetodeTerikat):
                return self.panggil_closure(
                    fungsi.isi.ayat, [fungsi.isi.objek, *argumen],
                    baris)
            if isinstance(fungsi.isi, KelasNilai):
                return self.buat_objek(fungsi.isi, argumen, baris)
            raise GalatTheOnes("Hanya ayat/fungsi bawaan yang bisa dipanggil", baris)
        nama = fungsi_node[2]
        ada = env.cari(nama)
        if ada is not None and isinstance(ada[0].isi, AyatNilai):
            return self.panggil_closure(ada[0].isi, argumen, baris)
        if ada is not None and isinstance(ada[0].isi, MetodeTerikat):
            return self.panggil_closure(
                ada[0].isi.ayat, [ada[0].isi.objek, *argumen], baris)
        if ada is not None and isinstance(ada[0].isi, KelasNilai):
            return self.buat_objek(ada[0].isi, argumen, baris)

        builtin = {
            "ucap": self.builtin_ucap,
            "tabayyun": self.builtin_tabayyun,
            "taubat": self.builtin_taubat,
            "tulis_berkas": self.builtin_tulis_berkas,
            "haram": self.builtin_haram,
            "panjang": self.builtin_panjang,
            "teks": self.builtin_teks,
            "angka": self.builtin_angka,
            "masukan": self.builtin_masukan,
            "baca_berkas": self.builtin_baca_berkas,
            "ambil_url": self.builtin_ambil_url,
            "argumen": self.builtin_argumen,
            "tambah": self.builtin_tambah,
            "potong": self.builtin_potong,
            "pisah": self.builtin_pisah,
            "gabung": self.builtin_gabung,
            "huruf_besar": self.builtin_huruf_besar,
            "huruf_kecil": self.builtin_huruf_kecil,
            "rapikan": self.builtin_rapikan,
            "ganti": self.builtin_ganti,
            "mengandung": self.builtin_mengandung,
            "kunci": self.builtin_kunci,
            "ada_kunci": self.builtin_ada_kunci,
            "pecahan": self.builtin_pecahan,
            "pembilang": self.builtin_pembilang,
            "penyebut": self.builtin_penyebut,
            "desimal": self.builtin_desimal,
            "hari_ini": self.builtin_hari_ini,
            "nama_hari": self.builtin_nama_hari,
            "format_tanggal": self.builtin_format_tanggal,
        }
        if nama in builtin:
            return builtin[nama](argumen, baris)
        if nama in self.ayat:
            return self.panggil_ayat(nama, argumen, baris)
        raise GalatTheOnes(f"Ayat/fungsi '{nama}' tidak ditemukan", baris)

    def buat_objek(self, kelas, argumen, baris):
        """Nama(...) — instansiasi posisional sesuai urutan medan.
        Medan amanah dibekukan mendalam (seperti amanah variabel)."""
        if len(argumen) != len(kelas.medan):
            raise GalatTheOnes(
                f"Kelas {kelas.nama} membutuhkan {len(kelas.medan)} "
                f"argumen medan ({', '.join(n for n, _ in kelas.medan)}), "
                f"diberikan {len(argumen)}", baris,
                inggris=f"Class {kelas.nama} needs "
                        f"{len(kelas.medan)} field argument(s), got "
                        f"{len(argumen)}")
        medan = {}
        for (nama_medan, amanah_medan), nilai in zip(kelas.medan,
                                                    argumen):
            medan[nama_medan] = _bekukan(nilai) if amanah_medan else nilai
        return Nilai(ObjekNilai(kelas, medan),
                     haram=_gabung_haram(*argumen),
                     luar=any(a.luar for a in argumen))

    def panggil_closure(self, closure, argumen, baris):
        if len(argumen) != len(closure.parameter):
            raise GalatTheOnes(
                f"Ayat '{closure.nama}' membutuhkan "
                f"{len(closure.parameter)} argumen, diberikan "
                f"{len(argumen)}", baris or closure.baris)
        env = Lingkungan(induk=closure.env)
        for nama_param, nilai in zip(closure.parameter, argumen):
            env.variabel[nama_param] = (nilai, False)
        self._kedalaman_ayat += 1
        try:
            if (self._batas_rekursi is not None
                    and self._kedalaman_ayat > self._batas_rekursi):
                raise GalatBatas(
                    f"Rekursi ayat terlalu dalam (batas "
                    f"{self._batas_rekursi} panggilan bersarang); "
                    "program dihentikan", baris or closure.baris,
                    inggris="Ayat recursion too deep; program stopped",
                    petunjuk="Periksa ayat yang memanggil dirinya "
                             "tanpa syarat berhenti; batas dapat "
                             "diatur lewat THEONES_BATAS_REKURSI")
            self.eksekusi_blok(closure.badan, env)
        except _Kembali as kembali:
            return kembali.nilai
        except (_Berhenti, _Lanjut):
            raise GalatTheOnes(
                "'berhenti'/'lanjut' hanya boleh di dalam "
                "perulangan di ayat yang sama",
                baris or closure.baris,
                inggris="'berhenti'/'lanjut' are only allowed "
                        "inside a loop in the same ayat")
        finally:
            self._kedalaman_ayat -= 1
        return Nilai(None)

    def panggil_ayat(self, nama, argumen, baris):
        parameter, badan, baris_def = self.ayat[nama]
        return self.panggil_closure(
            AyatNilai(nama, parameter, badan, self.global_env,
                      baris_def), argumen, baris)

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
                    baris,
                    inggris="Unverified (haram) data may not be spoken; "
                            "verify with tabayyun() and clean with "
                            "taubat() first")
        bagian = [format_nilai(n) for n in argumen]
        if sum(len(b) for b in bagian) > BATAS_TEKS:
            raise GalatBatas(
                "Yang diucapkan terlalu besar "
                f"(melebihi {BATAS_TEKS} karakter)", baris,
                inggris="Output too large")
        print(" ".join(bagian))
        return Nilai(None)

    def builtin_tabayyun(self, argumen, baris):
        """tabayyun(x) — cek label saja: benar bila ada dan halal.
        TIDAK membuka taubat untuk data haram.
        tabayyun(x, pemeriksa) — pemeriksa adalah ayat yang menerima
        x dan mengembalikan benar/salah. Bila benar, x ditandai
        terverifikasi dan taubat(x) sesudahnya sah. Bahasa menegakkan
        gerbangnya; kebenaran pemeriksaan adalah tanggung jawab
        penulis pemeriksa (seperti sanad: pemeriksa harus adil)."""
        if len(argumen) not in (1, 2):
            raise GalatTheOnes(
                "tabayyun() membutuhkan 1 argumen, atau 2 dengan "
                "ayat pemeriksa: tabayyun(x, pemeriksa)", baris)
        nilai = argumen[0]
        kosong = nilai.isi is None or (
            isinstance(nilai.isi, (str, list, dict))
            and len(nilai.isi) == 0)
        if len(argumen) == 1:
            return Nilai(not nilai.haram and not kosong)
        pemeriksa = argumen[1]
        if not isinstance(pemeriksa.isi, AyatNilai):
            raise GalatTheOnes(
                "Argumen kedua tabayyun harus ayat pemeriksa, mis. "
                "tabayyun(data, cek_data)", baris,
                inggris="tabayyun's second argument must be a checker "
                        "ayat")
        if kosong:
            return Nilai(False)
        try:
            hasil = self.panggil_closure(pemeriksa.isi, [nilai], baris)
        except GalatTheOnes:
            return Nilai(False)
        if kebenaran(hasil):
            nilai.terverifikasi = True
            return Nilai(True)
        return Nilai(False)

    def builtin_taubat(self, argumen, baris):
        """taubat(x[, konteks]) — sanitasi data haram yang SUDAH
        terverifikasi tabayyun(x, pemeriksa) menjadi halal.
        Konteks: "teks" (bawaan: buang karakter kontrol),
        "html" (escape &<>"'), "sql" (gandakan kutip tunggal,
        buang ; dan --), "shell" (kutip aman satu argumen).
        Sanitasi selalu spesifik konteks: hasil taubat sql tidak
        otomatis aman untuk shell/html, dan sebaliknya."""
        if len(argumen) not in (1, 2):
            raise GalatTheOnes(
                'taubat() membutuhkan 1 argumen, atau 2 dengan '
                'konteks: taubat(x, "sql"|"shell"|"html"|"teks")',
                baris)
        nilai = argumen[0]
        konteks = "teks"
        if len(argumen) == 2:
            if not isinstance(argumen[1].isi, str) or \
                    argumen[1].isi not in ("teks", "html", "sql",
                                           "shell"):
                raise GalatTheOnes(
                    'Konteks taubat harus "teks", "html", "sql", '
                    'atau "shell"', baris)
            konteks = argumen[1].isi
        if nilai.haram and not nilai.terverifikasi:
            raise GalatTheOnes(
                "Data haram belum terverifikasi: taubat() saja tidak "
                "cukup. Periksa dulu dengan tabayyun(x, pemeriksa)",
                baris,
                inggris="Unverified data: taubat() alone is not "
                        "enough; verify first with "
                        "tabayyun(x, pemeriksa)")
        return Nilai(self._bersihkan(nilai.isi, konteks), haram=False)

    def _bersihkan(self, isi, konteks="teks", _memo=None):
        # Sadar siklus seperti _bekukan: struktur berputar
        # dibersihkan apa adanya, bukan rekursi tanpa akhir.
        if _memo is None:
            _memo = {}
        if isinstance(isi, (list, dict, ObjekNilai)):
            if id(isi) in _memo:
                return _memo[id(isi)]
        if isinstance(isi, ObjekNilai):
            # Objek hasil taubat: salinan dengan medan dibersihkan
            # satu per satu; status amanah/beku dipertahankan.
            deklarasi = dict(isi.kelas.medan)
            bersih_objek = ObjekNilai(isi.kelas, {}, beku=isi.beku)
            _memo[id(isi)] = bersih_objek
            for k, v in isi.medan.items():
                bersih = Nilai(
                    self._bersihkan(v.isi, konteks, _memo),
                    haram=False)
                bersih_objek.medan[k] = (
                    _bekukan(bersih) if deklarasi.get(k) else bersih)
            return bersih_objek
        if isinstance(isi, str):
            return self._sanitasi_teks(isi, konteks)
        if isinstance(isi, list):
            hasil = []
            _memo[id(isi)] = hasil
            hasil.extend(
                Nilai(self._bersihkan(e.isi, konteks, _memo),
                      haram=False)
                if isinstance(e, Nilai) else e for e in isi)
            return hasil
        if isinstance(isi, dict):
            hasil = {}
            _memo[id(isi)] = hasil
            hasil.update(
                {k: Nilai(self._bersihkan(v.isi, konteks, _memo),
                          haram=False)
                 for k, v in isi.items()})
            return hasil
        return isi

    @staticmethod
    def _sanitasi_teks(teks, konteks):
        # Karakter kontrol (termasuk NUL) selalu dibuang; tab/newline
        # dipertahankan hanya untuk konteks teks/html.
        if konteks in ("sql", "shell"):
            teks = re.sub(r"[\x00-\x1f\x7f]", " ", teks)
        else:
            teks = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]",
                          "", teks)
        if konteks == "html":
            return _html.escape(teks, quote=True)
        if konteks == "sql":
            # Literal SQL aman: kutip tunggal digandakan; pemisah
            # pernyataan dan komentar dibuang.
            return teks.replace("'", "''").replace(";", "") \
                .replace("--", "-").strip()
        if konteks == "shell":
            # Satu argumen shell aman: kutip tunggal membungkus,
            # kutip tunggal di dalam ditutup-diescape-dibuka lagi.
            return "'" + teks.replace("'", "'\\''") + "'"
        # Konteks teks: hanya karakter kontrol dibuang; spasi
        # bermakna dipertahankan (rapikan() untuk memangkas).
        return teks

    def builtin_haram(self, argumen, baris):
        """Tandai data sebagai haram (belum terverifikasi)."""
        nilai = self._satu_argumen("haram", argumen, baris)
        return Nilai(nilai.isi, haram=True, luar=nilai.luar)

    def builtin_panjang(self, argumen, baris):
        nilai = self._satu_argumen("panjang", argumen, baris)
        if not isinstance(nilai.isi, (str, list, dict)):
            raise GalatTheOnes("panjang() hanya untuk teks/daftar/kamus",
                               baris)
        return _turunan(len(nilai.isi), nilai)

    def builtin_teks(self, argumen, baris):
        nilai = self._satu_argumen("teks", argumen, baris)
        return _turunan(format_nilai(nilai), nilai)

    def builtin_angka(self, argumen, baris):
        nilai = self._satu_argumen("angka", argumen, baris)
        if isinstance(nilai.isi, Fraction):
            # Pecahan utuh jadi bilangan bulat; selain itu tetap pecahan
            # eksak (pakai desimal() bila memang ingin kira-kira).
            hasil = (nilai.isi.numerator
                     if nilai.isi.denominator == 1 else nilai.isi)
            return _turunan(hasil, nilai)
        try:
            hasil = float(nilai.isi)
        except (TypeError, ValueError, OverflowError):
            raise GalatTheOnes(
                f"Tidak bisa mengubah {format_nilai(nilai)!r} menjadi angka", baris)
        if hasil.is_integer():
            hasil = int(hasil)
        return _turunan(hasil, nilai)

    def builtin_masukan(self, argumen, baris):
        """Baca masukan pengguna. Hasilnya selalu haram sampai ditaubatkan."""
        prompt = format_nilai(argumen[0]) if argumen else ""
        if argumen and argumen[0].haram:
            raise GalatTheOnes("Prompt masukan tidak boleh haram", baris)
        try:
            teks = input(prompt)
        except EOFError:
            teks = ""
        return Nilai(teks, haram=True, luar=True)

    def builtin_baca_berkas(self, argumen, baris):
        """Baca berkas teks di dalam sandbox folder program (atau
        pohon yang diberikan pengguna lewat argumen). Isinya data
        dari luar: haram + luar sampai tabayyun(x, pemeriksa)."""
        nilai = self._satu_argumen("baca_berkas", argumen, baris)
        if not isinstance(nilai.isi, str):
            raise GalatTheOnes("baca_berkas() membutuhkan jalur teks", baris)
        berkas = self._jalur_aman(nilai.isi, baris)
        try:
            isi = berkas.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            raise GalatTheOnes(
                f"Tidak bisa membaca berkas {nilai.isi}: bukan "
                "teks UTF-8 yang sah", baris)
        except OSError as galat:
            raise GalatTheOnes(
                f"Tidak bisa membaca berkas {nilai.isi}: {galat.strerror}",
                baris)
        return Nilai(isi, haram=True, luar=True)

    # -- jaringan dengan tabayyun (v0.5) ---------------------------------------
    _AMBIL_BATAS_BYTE = 1024 * 1024   # 1 MB
    _AMBIL_BATAS_DETIK = 5.0
    _AMBIL_MAKS_ALIHAN = 5

    def builtin_ambil_url(self, argumen, baris):
        """ambil_url(url) — ambil teks dari jaringan (tabayyun /
        laa tufsidu: jangan merusak, jangan percaya buta).

        Aturan: hanya https (port 443); pengecualian uji eksplisit
        http://127.0.0.1 dan http://localhost untuk server lokal.
        URL haram ditolak (verifikasi dulu). Penjaga SSRF: nama host
        diselesaikan dan SEMUA IP hasilnya harus publik — privat/
        loopback/link-local/multicast/reserved ditolak, termasuk
        pada setiap pengalihan (redirect). Koneksi dibuat ke IP
        yang sudah diperiksa itu (bukan resolusi kedua), dengan
        SNI + verifikasi sertifikat atas nama host aslinya, jadi
        celah DNS-rebinding antara periksa dan sambung tertutup.
        Batas 5 detik total dan 1 MB; hasil selalu haram + luar."""
        nilai = self._satu_argumen("ambil_url", argumen, baris)
        if not isinstance(nilai.isi, str):
            raise GalatTheOnes("ambil_url() membutuhkan URL teks", baris)
        if nilai.haram:
            raise GalatTheOnes(
                "URL haram tidak boleh diambil. Verifikasi dengan "
                "tabayyun(x, pemeriksa) lalu taubat() dulu", baris,
                inggris="An unverified (haram) URL may not be "
                        "fetched; verify with tabayyun(x, pemeriksa) "
                        "and clean with taubat() first")
        tenggat = time.monotonic() + self._AMBIL_BATAS_DETIK
        url = nilai.isi.strip()
        # Pengecualian uji lokal hanya berlaku bila URL AWAL memang
        # lokal: server publik tidak boleh mengalihkan program ke
        # layanan lokal (itu SSRF lewat pengalihan).
        try:
            awal = urllib.parse.urlsplit(url)
        except ValueError:
            raise GalatTheOnes(f"URL tidak valid: {url!r}", baris)
        asal_lokal = (awal.scheme.lower() == "http"
                      and (awal.hostname or "").lower()
                      in ("127.0.0.1", "localhost"))
        for _ in range(self._AMBIL_MAKS_ALIHAN + 1):
            status, kepala, badan = self._ambil_sekali(
                url, baris, tenggat, izinkan_lokal=asal_lokal)
            if status in (301, 302, 303, 307, 308):
                lokasi = kepala.get("location")
                if not lokasi:
                    raise GalatTheOnes(
                        f"Pengalihan HTTP {status} tanpa tujuan",
                        baris)
                # Tujuan pengalihan diperiksa ulang penuh di putaran
                # berikutnya: skema, host, dan IP-nya.
                try:
                    url = urllib.parse.urljoin(url, lokasi)
                except ValueError:
                    raise GalatTheOnes(
                        "Tujuan pengalihan URL tidak valid", baris)
                continue
            if not 200 <= status < 300:
                raise GalatTheOnes(
                    f"ambil_url gagal: HTTP {status} dari "
                    f"{urllib.parse.urlsplit(url).hostname}", baris,
                    inggris=f"ambil_url failed: HTTP {status}")
            if kepala.get("content-encoding", "").lower() == "gzip":
                try:
                    with gzip.GzipFile(fileobj=io.BytesIO(badan)) as gz:
                        badan = gz.read(self._AMBIL_BATAS_BYTE + 1)
                except OSError:
                    raise GalatTheOnes(
                        "Isi gzip dari server tidak valid", baris)
                if len(badan) > self._AMBIL_BATAS_BYTE:
                    raise GalatTheOnes(
                        "Isi URL melebihi batas 1 MB; ditolak", baris)
            return Nilai(badan.decode("utf-8", errors="replace"),
                         haram=True, luar=True)
        raise GalatTheOnes(
            "Terlalu banyak pengalihan (maks "
            f"{self._AMBIL_MAKS_ALIHAN})", baris)

    def _periksa_url(self, url, baris, izinkan_lokal=False):
        """Validasi skema/host/port; kembalikan
        (skema, host, port, jalur_query, daftar_ip_terverifikasi)."""
        if any(ord(c) <= 32 or ord(c) == 127 or c == "\\"
               for c in url):
            raise GalatTheOnes(
                "URL mengandung spasi/karakter kontrol; ditolak",
                baris)
        try:
            bagian = urllib.parse.urlsplit(url)
            host = (bagian.hostname or "").lower()
        except ValueError:
            raise GalatTheOnes(f"URL tidak valid: {url!r}", baris)
        skema = bagian.scheme.lower()
        uji_lokal = (izinkan_lokal and skema == "http"
                     and host in ("127.0.0.1", "localhost"))
        if skema != "https" and not uji_lokal:
            raise GalatTheOnes(
                "ambil_url hanya menerima https:// (pengecualian uji: "
                "http://127.0.0.1 dan http://localhost); "
                f"skema/host {skema}://{host} ditolak", baris,
                inggris="ambil_url only accepts https:// (test "
                        "exception: http://127.0.0.1 and "
                        "http://localhost)")
        if not host:
            raise GalatTheOnes("URL tanpa nama host ditolak", baris)
        if bagian.username or bagian.password:
            raise GalatTheOnes(
                "URL berisi nama pengguna/sandi ditolak", baris,
                inggris="URLs with embedded credentials are refused")
        try:
            port = bagian.port
        except ValueError:
            raise GalatTheOnes("Port URL tidak valid", baris)
        if skema == "https":
            if port is not None and port != 443:
                raise GalatTheOnes(
                    "ambil_url https hanya port 443", baris)
            port = 443
        else:
            port = port or 80
        jalur = bagian.path or "/"
        if bagian.query:
            jalur += "?" + bagian.query
        # Penjaga SSRF: selesaikan host, periksa semua IP.
        try:
            hasil_dns = socket.getaddrinfo(host, port,
                                           proto=socket.IPPROTO_TCP)
        except (OSError, UnicodeError):
            raise GalatTheOnes(
                f"Nama host {host} tidak bisa diselesaikan", baris)
        ip_list = []
        for keluarga, _, _, _, alamat in hasil_dns:
            ip = ipaddress.ip_address(alamat[0])
            if ip not in ip_list:
                ip_list.append(ip)
        if not ip_list:
            raise GalatTheOnes(
                f"Nama host {host} tidak punya alamat IP", baris)
        if not uji_lokal:
            for ip in ip_list:
                if (ip.is_private or ip.is_loopback
                        or ip.is_link_local or ip.is_multicast
                        or ip.is_reserved or ip.is_unspecified):
                    raise GalatTheOnes(
                        f"Alamat {host} mengarah ke IP non-publik "
                        f"({ip}); ditolak (penjaga SSRF)", baris,
                        inggris=f"{host} resolves to a non-public IP "
                                f"({ip}); refused (SSRF guard)")
        return skema, host, port, jalur, ip_list

    def _ambil_sekali(self, url, baris, tenggat, izinkan_lokal=False):
        """Satu permintaan GET ke IP terverifikasi; kembalikan
        (status, kepala_dict, badan_bytes <= batas+1)."""
        skema, host, port, jalur, ip_list = self._periksa_url(
            url, baris, izinkan_lokal=izinkan_lokal)
        # Coba IP terverifikasi berurutan (mis. localhost ::1 lalu
        # 127.0.0.1); kegagalan sambung saja yang boleh lanjut ke IP
        # berikutnya — kegagalan TLS sesudah tersambung tidak.
        soket = None
        galat_terakhir = None
        for ip in ip_list:
            sisa = tenggat - time.monotonic()
            if sisa <= 0:
                raise GalatTheOnes(
                    "ambil_url melewati batas waktu 5 detik", baris,
                    inggris="ambil_url exceeded the 5 second timeout")
            try:
                soket = socket.create_connection((str(ip), port),
                                                 timeout=sisa)
                break
            except OSError as galat:
                galat_terakhir = galat
        if soket is None:
            raise GalatTheOnes(
                f"Tidak bisa menyambung ke {host}: "
                f"{galat_terakhir.strerror or galat_terakhir}", baris)
        try:
            if skema == "https":
                konteks = ssl.create_default_context()
                soket = konteks.wrap_socket(soket,
                                            server_hostname=host)
            soket.settimeout(max(0.1, tenggat - time.monotonic()))
            host_header = f"[{host}]" if ":" in host else host
            if (skema, port) not in (("https", 443), ("http", 80)):
                host_header += f":{port}"
            permintaan = (
                f"GET {jalur} HTTP/1.1\r\n"
                f"Host: {host_header}\r\n"
                "User-Agent: THE-ONES/ambil_url\r\n"
                "Accept: */*\r\n"
                "Accept-Encoding: gzip\r\n"
                "Connection: close\r\n\r\n")
            soket.sendall(permintaan.encode("utf-8"))
            respons = http.client.HTTPResponse(soket, method="GET")
            respons.begin()
            kepala = {k.lower(): v for k, v in respons.getheaders()}
            badan = respons.read(self._AMBIL_BATAS_BYTE + 1)
            if len(badan) > self._AMBIL_BATAS_BYTE:
                raise GalatTheOnes(
                    "Isi URL melebihi batas 1 MB; ditolak", baris,
                    inggris="URL body exceeds the 1 MB cap; refused")
            return respons.status, kepala, badan
        except GalatTheOnes:
            raise
        except (OSError, ssl.SSLError, UnicodeError,
                http.client.HTTPException) as galat:
            if time.monotonic() >= tenggat:
                raise GalatTheOnes(
                    "ambil_url melewati batas waktu 5 detik", baris,
                    inggris="ambil_url exceeded the 5 second timeout")
            raise GalatTheOnes(
                f"ambil_url gagal dari {host}: {galat}", baris)
        finally:
            try:
                soket.close()
            except OSError:
                pass

    def builtin_tulis_berkas(self, argumen, baris):
        """tulis_berkas(jalur, isi[, "tambah"]) — tulis teks di dalam
        sandbox folder program saja. Isi haram ditolak (seperti
        ucap): verifikasi dan bersihkan dulu."""
        if len(argumen) not in (2, 3):
            raise GalatTheOnes(
                'tulis_berkas() membutuhkan jalur dan isi, '
                'mis. tulis_berkas("catatan.txt", teks)', baris)
        jalur, isi = argumen[0], argumen[1]
        if not isinstance(jalur.isi, str):
            raise GalatTheOnes("tulis_berkas() membutuhkan jalur teks",
                               baris)
        if isi.haram:
            raise GalatTheOnes(
                "Data haram tidak boleh ditulis ke berkas. "
                "Verifikasi dengan tabayyun(x, pemeriksa) lalu "
                "taubat() dulu", baris)
        mode = "w"
        if len(argumen) == 3:
            if argumen[2].isi == "tambah":
                mode = "a"
            elif argumen[2].isi != "tulis":
                raise GalatTheOnes(
                    'Mode tulis_berkas hanya "tulis" atau "tambah"',
                    baris)
        berkas = self._jalur_aman(jalur.isi, baris, untuk_tulis=True)
        try:
            berkas.parent.mkdir(parents=True, exist_ok=True)
            with open(berkas, mode, encoding="utf-8") as f:
                f.write(format_nilai(isi))
        except UnicodeEncodeError:
            raise GalatTheOnes(
                "Isi tidak bisa ditulis sebagai teks UTF-8", baris)
        except OSError as galat:
            raise GalatTheOnes(
                f"Tidak bisa menulis berkas {jalur.isi}: "
                f"{galat.strerror}", baris)
        return Nilai(True)

    def builtin_argumen(self, argumen, baris):
        """Argumen baris perintah sesudah nama program, sebagai daftar
        teks. Data dari luar: daftar dan isinya berstatus haram sampai
        diverifikasi/dibersihkan (tabayyun/taubat)."""
        if argumen:
            raise GalatTheOnes("argumen() tidak membutuhkan argumen", baris)
        return Nilai([Nilai(a, haram=True, luar=True)
                      for a in self.argumen_program],
                     haram=True, luar=True)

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
        if isinstance(daftar.isi, DaftarBeku):
            raise GalatTheOnes(
                "Daftar ini adalah amanah (beku); tambah() ditolak "
                "agar alias tidak bisa mengubah titipan", baris,
                inggris="This list is a frozen amanah; tambah() is "
                        "refused so aliases cannot change the trust")
        nilai = argumen[1]
        if len(daftar.isi) + 1 > BATAS_DAFTAR:
            raise GalatBatas(
                "Daftar terlalu besar "
                f"(melebihi {BATAS_DAFTAR} elemen)", baris,
                inggris="List too large")
        return _turunan(list(daftar.isi) + [nilai], daftar, nilai)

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
        awal = _ke_bilangan_bulat(
            argumen[1].isi, baris,
            "Batas potong() harus angka hingga")
        akhir = (_ke_bilangan_bulat(
            argumen[2].isi, baris,
            "Batas potong() harus angka hingga")
            if len(argumen) == 3 else None)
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
        bagian = []
        total = 0
        for e in daftar.isi:
            teks_e = format_nilai(e)
            total += len(teks_e) + len(pemisah)
            if total > BATAS_TEKS:
                raise GalatBatas(
                    "Teks hasil gabung() terlalu besar "
                    f"(melebihi {BATAS_TEKS} karakter)", baris,
                    inggris="gabung() result too large")
            bagian.append(teks_e)
        return Nilai(pemisah.join(bagian), haram=haram)

    def builtin_huruf_besar(self, argumen, baris):
        nilai = self._teks("huruf_besar",
                           self._satu_argumen("huruf_besar", argumen, baris),
                           baris)
        return _turunan(nilai.isi.upper(), nilai)

    def builtin_huruf_kecil(self, argumen, baris):
        nilai = self._teks("huruf_kecil",
                           self._satu_argumen("huruf_kecil", argumen, baris),
                           baris)
        return _turunan(nilai.isi.lower(), nilai)

    def builtin_rapikan(self, argumen, baris):
        """rapikan(teks) — buang spasi di awal/akhir."""
        nilai = self._teks("rapikan",
                           self._satu_argumen("rapikan", argumen, baris),
                           baris)
        return _turunan(nilai.isi.strip(), nilai)

    def builtin_ganti(self, argumen, baris):
        """ganti(teks, lama, baru)."""
        if len(argumen) != 3:
            raise GalatTheOnes("ganti() membutuhkan tepat 3 argumen", baris)
        teks, lama, baru = (self._teks("ganti", a, baris) for a in argumen)
        # Perkirakan ukuran hasil SEBELUM mengganti: ganti(x, "a", x)
        # pada teks besar bisa meledak eksponensial dalam satu langkah.
        if lama.isi == "":
            perkiraan = (len(teks.isi)
                         + (len(teks.isi) + 1) * len(baru.isi))
        else:
            jumlah = teks.isi.count(lama.isi)
            perkiraan = (len(teks.isi)
                         + jumlah * (len(baru.isi) - len(lama.isi)))
        if perkiraan > BATAS_TEKS:
            raise GalatBatas(
                "Teks hasil ganti() terlalu besar "
                f"(melebihi {BATAS_TEKS} karakter)", baris,
                inggris="ganti() result too large")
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
        if isinstance(wadah.isi, dict):
            try:
                return Nilai(bagian.isi in wadah.isi)
            except TypeError:
                return Nilai(False)
        raise GalatTheOnes("mengandung() hanya untuk teks/daftar/kamus",
                           baris)

    # -- kamus (v0.3) -----------------------------------------------------------
    def _kamus(self, nama, nilai, baris):
        if not isinstance(nilai.isi, dict):
            raise GalatTheOnes(
                f"{nama}() membutuhkan kamus, mis. {{\"nama\": \"Fatimah\"}}",
                baris,
                inggris=f"{nama}() needs a dictionary")
        return nilai

    def builtin_kunci(self, argumen, baris):
        """kunci(kamus) -> daftar kunci kamus, sesuai urutan masuk."""
        kamus = self._kamus("kunci",
                            self._satu_argumen("kunci", argumen, baris),
                            baris)
        return Nilai([Nilai(k, haram=kamus.haram) for k in kamus.isi],
                     haram=kamus.haram)

    def builtin_ada_kunci(self, argumen, baris):
        """ada_kunci(kamus, kunci) -> benar/salah."""
        if len(argumen) != 2:
            raise GalatTheOnes("ada_kunci() membutuhkan tepat 2 argumen",
                               baris)
        kamus = self._kamus("ada_kunci", argumen[0], baris)
        try:
            return Nilai(argumen[1].isi in kamus.isi)
        except TypeError:
            return Nilai(False)

    # -- pecahan eksak (v0.3) ---------------------------------------------------
    def builtin_pecahan(self, argumen, baris):
        """pecahan(pembilang, penyebut) -> pecahan eksak, mis. pecahan(1, 8)."""
        if len(argumen) != 2:
            raise GalatTheOnes(
                "pecahan() membutuhkan pembilang dan penyebut, "
                "mis. pecahan(1, 8)", baris)
        pembilang, penyebut = argumen
        if not isinstance(pembilang.isi, (int, Fraction)) or \
                not isinstance(penyebut.isi, (int, Fraction)):
            raise GalatTheOnes(
                "pecahan() membutuhkan bilangan bulat", baris)
        try:
            hasil = Fraction(pembilang.isi, penyebut.isi)
        except ZeroDivisionError:
            raise GalatTheOnes(
                "Penyebut pecahan tidak boleh nol", baris,
                inggris="A fraction's denominator may not be zero")
        return Nilai(hasil, haram=_gabung_haram(*argumen))

    def _pecahan_dari(self, nama, nilai, baris):
        if isinstance(nilai.isi, Fraction):
            return nilai.isi
        if isinstance(nilai.isi, int):
            return Fraction(nilai.isi)
        raise GalatTheOnes(f"{nama}() hanya untuk pecahan/bilangan bulat",
                           baris)

    def builtin_pembilang(self, argumen, baris):
        nilai = self._satu_argumen("pembilang", argumen, baris)
        return Nilai(self._pecahan_dari("pembilang", nilai, baris).numerator,
                     haram=nilai.haram)

    def builtin_penyebut(self, argumen, baris):
        nilai = self._satu_argumen("penyebut", argumen, baris)
        return Nilai(
            self._pecahan_dari("penyebut", nilai, baris).denominator,
            haram=nilai.haram)

    def builtin_desimal(self, argumen, baris):
        """desimal(x) -> bentuk desimal (kira-kira) dari pecahan/angka.
        Sadar dan disengaja: eksak adalah bawaan, kira-kira pilihan."""
        nilai = self._satu_argumen("desimal", argumen, baris)
        if not isinstance(nilai.isi, (int, float, Fraction)):
            raise GalatTheOnes("desimal() hanya untuk angka/pecahan", baris)
        try:
            return _turunan(float(nilai.isi), nilai)
        except OverflowError:
            raise GalatTheOnes(
                "Angka terlalu besar untuk bentuk desimal", baris,
                inggris="Number too large for decimal form")

    # -- tanggal & waktu (v0.3) ---------------------------------------------------
    _NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat",
                  "Sabtu", "Minggu"]
    _NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
                   "Juli", "Agustus", "September", "Oktober", "November",
                   "Desember"]

    def builtin_hari_ini(self, argumen, baris):
        """hari_ini() -> tanggal hari ini sebagai teks 'YYYY-MM-DD'."""
        if argumen:
            raise GalatTheOnes("hari_ini() tidak membutuhkan argumen", baris)
        return Nilai(datetime.date.today().isoformat())

    def builtin_nama_hari(self, argumen, baris):
        """nama_hari() -> nama hari ini; nama_hari('YYYY-MM-DD') untuk
        tanggal tertentu."""
        if len(argumen) > 1:
            raise GalatTheOnes("nama_hari() membutuhkan 0 atau 1 argumen",
                               baris)
        tanggal = (self._tanggal_dari(argumen[0], baris) if argumen
                   else datetime.date.today())
        haram = argumen[0].haram if argumen else False
        return Nilai(self._NAMA_HARI[tanggal.weekday()], haram=haram)

    def builtin_format_tanggal(self, argumen, baris):
        """format_tanggal('YYYY-MM-DD') -> '11 Desember 2026'."""
        nilai = self._satu_argumen("format_tanggal", argumen, baris)
        tanggal = self._tanggal_dari(nilai, baris)
        return Nilai(
            f"{tanggal.day} {self._NAMA_BULAN[tanggal.month - 1]} "
            f"{tanggal.year}", haram=nilai.haram)

    def _tanggal_dari(self, nilai, baris):
        if not isinstance(nilai.isi, str):
            raise GalatTheOnes(
                "Tanggal harus teks 'YYYY-MM-DD', mis. \"2026-12-11\"",
                baris)
        try:
            return datetime.date.fromisoformat(nilai.isi.strip())
        except ValueError:
            raise GalatTheOnes(
                f"Tanggal {nilai.isi!r} tidak dikenal", baris,
                inggris=f"Unrecognised date {nilai.isi!r}",
                petunjuk="Tulis tanggal sebagai \"YYYY-MM-DD\", "
                         "mis. \"2026-12-11\"")

    def builtin_hisab_catat(self, argumen, baris):
        if len(argumen) != 1:
            raise GalatTheOnes("hisab.catat() membutuhkan tepat 1 argumen", baris)
        nilai = argumen[0]
        if nilai.haram:
            raise GalatTheOnes(
                "Data haram tidak boleh masuk catatan hisab. "
                "Verifikasi dengan tabayyun(x, pemeriksa) lalu "
                "taubat() dulu", baris)
        self._catat_hisab(format_nilai(nilai))
        return Nilai(None)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def jalankan_sumber(sumber, direktori=".", argumen=None, izin=None):
    try:
        return _jalankan_sumber(sumber, direktori=direktori,
                                argumen=argumen, izin=izin)
    except RecursionError:
        # Bersarang terlalu dalam (kurung/blok/ekspresi/struktur):
        # galat anggun, bukan traceback Python. CLI memberi stack
        # besar, jadi ini terutama menjaga pemakai API in-process.
        raise GalatTheOnes(
            "Program terlalu dalam bersarang; sederhanakan "
            "kurung/blok/ekspresinya",
            inggris="Program nested too deeply")
    except MemoryError:
        raise GalatBatas(
            "Program kehabisan memori; dihentikan",
            inggris="Program ran out of memory; stopped")


def _jalankan_sumber(sumber, direktori=".", argumen=None, izin=None):
    token = lex(sumber)
    program = Parser(token).parse_program()
    Interpreter(direktori=direktori, argumen=argumen,
                izin=izin).jalankan(program)


def main(argv):
    # Teks program bisa mengandung surrogate lone (mis. "\ud800"):
    # jangan sampai mencetaknya meledak UnicodeEncodeError.
    for aliran in (sys.stdout, sys.stderr):
        try:
            aliran.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) == 2 else 2
    if argv[1] in ("-v", "--version"):
        print(f"THE ONES v{VERSI}")
        return 0
    if argv[1] == "--tafsir":
        # Jelaskan program tanpa menjalankannya (alat/tafsir.py).
        if len(argv) < 3:
            print("Penggunaan: python3 theones.py --tafsir "
                  "program.ones", file=sys.stderr)
            return 2
        import importlib.util
        jalur_tafsir = Path(__file__).resolve().parent / "alat" \
            / "tafsir.py"
        spec = importlib.util.spec_from_file_location(
            "theones_tafsir", jalur_tafsir)
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        return modul.main(["tafsir.py", argv[2]])
    try:
        with open(argv[1], encoding="utf-8") as berkas:
            sumber = berkas.read()
    except OSError as galat:
        print(f"Galat: tidak bisa membaca {argv[1]}: {galat.strerror}",
              file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"Galat: {argv[1]} bukan teks UTF-8 yang sah",
              file=sys.stderr)
        return 1
    # Rekursi ayat THE ONES adalah rekursi Python di runtime bootstrap
    # ini; interpreter self-host (selfhost/theones.ones) menumpuknya
    # berlapis-lapis. Beri ruang yang lapang: batas rekursi besar dan
    # stack thread besar, supaya program dalam tidak crash.
    sys.setrecursionlimit(1000000)
    hasil = {}

    def kerja():
        try:
            # Berkas/folder yang diberikan pengguna lewat argumen
            # adalah izin eksplisit: pohon foldernya boleh dibaca
            # program (sandbox baca_berkas), selebihnya tidak.
            izin = []
            for a in argv[2:]:
                calon = Path(a)
                if calon.exists():
                    izin.append(str(calon.resolve().parent
                                    if calon.is_file()
                                    else calon.resolve()))
                    if calon.is_file() and calon.suffix == ".ones":
                        # Program yang diberikan pengguna: pohon
                        # proyeknya (folder induk) ikut diizinkan,
                        # agar impor pustaka ../pustaka terbaca
                        # interpreter self-host.
                        izin.append(str(calon.resolve().parent.parent))
            jalankan_sumber(
                sumber,
                direktori=str(Path(argv[1]).resolve().parent),
                argumen=argv[2:], izin=izin)
            hasil["kode"] = 0
        except GalatTheOnes as galat:
            print(f"Galat: {galat}", file=sys.stderr)
            hasil["kode"] = 1
        except RecursionError:
            print("Galat: rekursi terlalu dalam", file=sys.stderr)
            hasil["kode"] = 1

    try:
        threading.stack_size(512 * 1024 * 1024)
    except (ValueError, RuntimeError):
        pass
    utas = threading.Thread(target=kerja)
    utas.start()
    utas.join()
    return hasil.get("kode", 1)


def main_cli():
    """Titik masuk perintah konsol `theones` (lihat pyproject.toml).

    Console script dipanggil tanpa argumen, sedangkan main() menerima
    argv lengkap; pembungkus tipis ini menjembatani keduanya.
    """
    sys.exit(main(sys.argv))


if __name__ == "__main__":
    main_cli()
