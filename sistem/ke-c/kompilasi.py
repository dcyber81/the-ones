#!/usr/bin/env python3
"""Kompiler subset THE ONES (.ones) -> C99 -> biner native.

Bukti jalan keluar bootstrap: program .ones dalam subset yang
didokumentasikan (lihat README.md di direktori ini) diterjemahkan
menjadi sumber C99 mandiri, lalu bila diminta dibangun dengan
`cc -std=c99 -O2 -Wall` menjadi biner native. Saat biner itu jalan,
tidak ada Python dan tidak ada interpreter THE ONES yang terlibat.

Lexer dan parser TIDAK ditulis ulang: berkas ini memuat theones.py
dari root repo lewat importlib dan memakai lex()/Parser-nya, supaya
sintaks yang diterima persis sama dengan interpreter. Yang baru di
sini hanyalah penyimpulan jenis (untuk tanda tangan ayat pengguna),
pemeriksaan subset, dan pembangkit kode C. Konstruk di luar subset
adalah galat kompilasi yang menyebut konstruk dan barisnya — tidak
pernah diterjemahkan diam-diam menjadi kode yang salah.

Pakai:
    python3 sistem/ke-c/kompilasi.py program.ones -o program.c
    python3 sistem/ke-c/kompilasi.py program.ones -o program.c \
        --bangun program
    python3 sistem/ke-c/kompilasi.py program.ones   # C ke stdout

Kode keluar: 0 sukses; 1 berkas tidak terbaca / galat kompilasi /
cc gagal; 2 cara pakai salah (argparse).
"""

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT_REPO = Path(__file__).resolve().parents[2]


def muat_theones():
    """Muat theones.py dari root repo (lex/Parser/GalatTheOnes saja
    yang dipakai; Interpreter tidak disentuh)."""
    jalur = ROOT_REPO / "theones.py"
    spec = importlib.util.spec_from_file_location("theones_induk", jalur)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


theones = muat_theones()


class GalatKompilasi(Exception):
    """Konstruk di luar subset / tidak sah untuk target C."""

    def __init__(self, pesan, baris=None):
        self.pesan = pesan
        self.baris = baris
        super().__init__(pesan)

    def __str__(self):
        if self.baris:
            return f"Baris {self.baris}: {self.pesan}"
        return self.pesan


# Jenis nilai dalam subset. Daftar dan kamus homogen: satu daftar
# berisi angka semua atau teks semua; satu kamus berkunci teks dengan
# nilai satu jenis (angka/teks/benar). "kamus belum" adalah kamus
# kosong yang jenis nilainya belum diketahui (ditentukan penugasan
# kunci pertama); di C ia tetap struct Kamus yang sama.
ANGKA = "angka"                    # Pecahan eksak (struct Pecahan)
TEKS = "teks"                      # const char *
BENAR = "benar"                    # int 0/1
DAFTAR_ANGKA = "daftar angka"      # DaftarAngka (penunjuk ke header heap)
DAFTAR_TEKS = "daftar teks"        # DaftarTeks (struct nilai)
KAMUS_ANGKA = "kamus angka"        # Kamus (penunjuk ke header heap)
KAMUS_TEKS = "kamus teks"
KAMUS_BENAR = "kamus benar"
KAMUS_BELUM = "kamus (jenis nilai belum diketahui)"
KOSONG = "kosong"                  # ayat tanpa kembali bernilai (void)

JENIS_WADAH = (DAFTAR_ANGKA, DAFTAR_TEKS, KAMUS_ANGKA, KAMUS_TEKS,
               KAMUS_BENAR, KAMUS_BELUM)

# Nama yang tidak boleh dipakai ayat pengguna: di interpreter fungsi
# bawaan ini menang atas ayat bernama sama, jadi ayatnya tidak akan
# pernah terpanggil. Ditolak terang-terangan di sini.
NAMA_BAWAAN = {"ucap", "teks", "panjang", "tambah", "tabayyun", "hisab"}

BATAS_LLONG = 2 ** 63 - 1
BATAS_REKURSI = 10000  # sama dengan bawaan interpreter


def adalah_kamus(jenis):
    return jenis in (KAMUS_ANGKA, KAMUS_TEKS, KAMUS_BENAR, KAMUS_BELUM)


def nilai_kamus(jenis):
    return {KAMUS_ANGKA: ANGKA, KAMUS_TEKS: TEKS,
            KAMUS_BENAR: BENAR}.get(jenis)


def kamus_dari_nilai(jenis_nilai):
    return {ANGKA: KAMUS_ANGKA, TEKS: KAMUS_TEKS,
            BENAR: KAMUS_BENAR}[jenis_nilai]


def elemen_daftar(jenis):
    return {DAFTAR_ANGKA: ANGKA, DAFTAR_TEKS: TEKS}.get(jenis)


def jenis_c(jenis):
    return {
        ANGKA: "Pecahan",
        TEKS: "const char *",
        BENAR: "int",
        DAFTAR_ANGKA: "DaftarAngka",
        DAFTAR_TEKS: "DaftarTeks",
        KAMUS_ANGKA: "Kamus",
        KAMUS_TEKS: "Kamus",
        KAMUS_BENAR: "Kamus",
        KAMUS_BELUM: "Kamus",
        KOSONG: "void",
    }[jenis]


def nilai_awal_c(jenis):
    return {
        ANGKA: "{0, 1}",
        TEKS: '""',
        BENAR: "0",
        DAFTAR_ANGKA: "NULL",
        DAFTAR_TEKS: "{NULL, 0, 0}",
        KAMUS_ANGKA: "NULL",
        KAMUS_TEKS: "NULL",
        KAMUS_BENAR: "NULL",
        KAMUS_BELUM: "NULL",
    }[jenis]


def nilai_kembali_c(jenis):
    """Nilai awal sebagai ekspresi return (compound literal C99
    butuh cast di posisi ekspresi)."""
    if jenis == ANGKA:
        return "((Pecahan){0, 1})"
    if jenis == DAFTAR_TEKS:
        return "((DaftarTeks){NULL, 0, 0})"
    return nilai_awal_c(jenis)


def cocok(jenis_diminta, jenis_diberikan):
    """Apakah nilai berjenis_diberikan boleh masuk tempat berjenis
    diminta? Ketat: benar yang disimpan sebagai angka akan tercetak
    1, bukan benar, jadi ditolak (koersi benar->angka hanya berlaku
    di aritmetika/perbandingan/indeks, tempat hasilnya sama dengan
    interpreter). Kamus belum cocok dengan kamus jenis apa pun
    (struct C-nya sama, jenis nilai dijaga penanda runtime)."""
    if jenis_diminta == jenis_diberikan:
        return True
    if adalah_kamus(jenis_diminta) and adalah_kamus(jenis_diberikan):
        return (jenis_diminta == KAMUS_BELUM
                or jenis_diberikan == KAMUS_BELUM)
    return False


def literal_c(teks, baris):
    """Teks Python -> literal string C yang aman: byte UTF-8 di luar
    ASCII tercetak di-escape oktal tiga digit, agar berkas C ASCII
    murni dan byte teksnya persis sama dengan sumber."""
    if "\x00" in teks:
        raise GalatKompilasi(
            "Teks mengandung karakter NUL; teks C tidak bisa "
            "menyimpannya", baris)
    bagian = ['"']
    for byte in teks.encode("utf-8"):
        if byte == 0x22:        # "
            bagian.append('\\"')
        elif byte == 0x5C:      # \
            bagian.append("\\\\")
        elif byte == 0x0A:
            bagian.append("\\n")
        elif byte == 0x09:
            bagian.append("\\t")
        elif byte == 0x0D:
            bagian.append("\\r")
        elif 0x20 <= byte < 0x7F:
            bagian.append(chr(byte))
        else:
            bagian.append(f"\\{byte:03o}")
    bagian.append('"')
    return "".join(bagian)


class Variabel:
    __slots__ = ("jenis", "amanah", "pasti", "beku")

    def __init__(self, jenis, amanah, pasti, beku=False):
        self.jenis = jenis
        self.amanah = amanah
        # pasti = terbukti sudah terisi di semua jalur menuju titik
        # ini (analisis definite-assignment sederhana).
        self.pasti = pasti
        # beku = terbukti memegang daftar/kamus amanah beku (termasuk
        # lewat alias), jadi tambah()/tugas indeks ditolak saat
        # kompilasi. Yang tidak terbukti dijaga penanda beku runtime.
        self.beku = beku

    def salin(self):
        return Variabel(self.jenis, self.amanah, self.pasti, self.beku)


class Fungsi:
    """Satu ayat tingkat surah: utama atau ayat pengguna."""

    __slots__ = ("nama", "parameter", "badan", "baris", "jenis_param",
                 "jenis_kembali", "lokal", "ada_kembali_nilai",
                 "ada_kembali_kosong")

    def __init__(self, nama, parameter, badan, baris):
        self.nama = nama
        self.parameter = parameter
        self.badan = badan
        self.baris = baris
        self.jenis_param = [None] * len(parameter)
        self.jenis_kembali = None
        self.lokal = {}       # lingkungan penyimpulan jenis
        self.ada_kembali_nilai = False
        self.ada_kembali_kosong = False
        self._pindai_kembali(badan)

    def _pindai_kembali(self, blok):
        for pernyataan in blok:
            jenis = pernyataan[0]
            if jenis == "kembali":
                if pernyataan[2] is None:
                    self.ada_kembali_kosong = True
                else:
                    self.ada_kembali_nilai = True
            elif jenis == "jika":
                for _, badan in pernyataan[2]:
                    self._pindai_kembali(badan)
                if pernyataan[3] is not None:
                    self._pindai_kembali(pernyataan[3])
            elif jenis in ("ulangi_kali", "ulangi_selama"):
                self._pindai_kembali(pernyataan[3])
            elif jenis == "ulangi_dalam":
                self._pindai_kembali(pernyataan[4])
            # ayat bersarang/kelas/tawakkal: ditolak pembangkit kode;
            # kembali di dalamnya bukan milik ayat ini.

    @property
    def nama_c(self):
        return "ayat_" + self.nama


def selalu_kembali(blok):
    """Apakah blok ini terbukti selalu berakhir lewat kembali
    bernilai? (Pernyataan kembali, atau jika/selain yang semua
    cabangnya selalu kembali.)"""
    for pernyataan in blok:
        if pernyataan[0] == "kembali" and pernyataan[2] is not None:
            return True
        if pernyataan[0] == "jika" and pernyataan[3] is not None:
            if all(selalu_kembali(badan) for _, badan in pernyataan[2]) \
                    and selalu_kembali(pernyataan[3]):
                return True
    return False


class PembangkitC:
    """Penyimpulan jenis tanda tangan ayat, lalu satu lintasan
    pembangkit kode C per ayat: periksa subset + jenis, kumpulkan
    baris badan fungsi dan deklarasi variabel lokalnya."""

    def __init__(self, niat, cetak_niat=False):
        self.niat = niat
        self.cetak_niat = cetak_niat
        self.fungsi = {}            # nama -> Fungsi (termasuk utama)
        self.urutan_fungsi = []     # Fungsi sesuai urutan sumber
        # Keadaan pembangkitan ayat yang sedang dikerjakan:
        self.fungsi_saat_ini = None
        self.lingkungan = {}        # nama -> Variabel
        self.badan = []             # baris C di dalam fungsi saat ini
        self.penghitung_sementara = 0
        self.kedalaman_ulangi = 0
        # Angkatan (hoisting) panggilan/indeks ke pernyataan sementara
        # sebelum pernyataan saat ini, agar urutan evaluasi kiri-ke-
        # kanan sama seperti interpreter (urutan argumen C tidak
        # ditentukan). Lihat angkat().
        self.tumpukan_awalan = []
        self.indentasi_awalan = 1
        self.boleh_angkat = True

    # -- util ---------------------------------------------------------
    def tolak(self, konstruk, baris, keterangan=""):
        pesan = (f"Konstruk di luar subset ke-C: {konstruk}. "
                 "Lihat tabel subset di sistem/ke-c/README.md")
        if keterangan:
            pesan += f" ({keterangan})"
        raise GalatKompilasi(pesan, baris)

    def nama_c(self, nama, baris):
        if not nama.isascii() or not (nama[0].isalpha() or nama[0] == "_"):
            raise GalatKompilasi(
                f"Nama '{nama}' tidak bisa menjadi nama C "
                "(subset ke-C hanya menerima nama ASCII)", baris)
        return "v_" + nama

    def sementara(self, awalan):
        self.penghitung_sementara += 1
        return f"__{awalan}{self.penghitung_sementara}"

    def tulis(self, baris_c, indentasi):
        self.badan.append("    " * indentasi + baris_c)

    def angkat(self, jenis, kode):
        """Nilai hasil panggilan ayat/pengindeksan: simpan dulu ke
        variabel sementara tepat sebelum pernyataan saat ini, supaya
        efek sampingnya (ucap/hisab di dalam ayat, galat indeks)
        terjadi dalam urutan kiri-ke-kanan seperti interpreter.
        Di operand kanan dan/atau angkatan dimatikan (harus tetap
        di dalam &&/|| agar hubung-singkat terjaga); di sana urutan
        argumen panggilan bersarang mengikuti C."""
        if not self.boleh_angkat or not self.tumpukan_awalan:
            return kode
        nama = self.sementara("t")
        self.tumpukan_awalan[-1].append(
            "    " * self.indentasi_awalan
            + f"{jenis_c(jenis)} {nama} = {kode};")
        return nama

    # -- program --------------------------------------------------------
    def bangkitkan(self, program, nama_sumber):
        _, niat, surah_list = program
        if len(surah_list) != 1:
            _, baris, nama, _ = surah_list[1]
            self.tolak(f"surah kedua ('{nama}')", baris,
                       "subset hanya satu surah")
        _, _, nama_surah, isi = surah_list[0]
        for pernyataan in isi:
            if pernyataan[0] == "kelas":
                self.tolak(f"kelas '{pernyataan[2]}'", pernyataan[1])
            if pernyataan[0] != "ayat":
                self.tolak(
                    f"pernyataan tingkat surah '{pernyataan[0]}'",
                    pernyataan[1],
                    "subset hanya ayat di dalam surah "
                    "(tanpa variabel global/impor)")
            _, baris, nama, parameter, badan = pernyataan
            if nama in NAMA_BAWAAN:
                self.tolak(f"ayat bernama '{nama}'", baris,
                           "nama itu milik fungsi bawaan subset")
            if nama in self.fungsi:
                raise GalatKompilasi(
                    f"Ayat '{nama}' didefinisikan dua kali", baris)
            if nama == "utama" and parameter:
                self.tolak("ayat utama berparameter", baris,
                           "ayat utama subset tidak menerima parameter")
            self.nama_c(nama, baris)  # periksa ASCII sejak awal
            if len(set(parameter)) != len(parameter):
                raise GalatKompilasi(
                    f"Ayat '{nama}' punya parameter bernama sama", baris)
            fungsi = Fungsi(nama, parameter, badan, baris)
            self.fungsi[nama] = fungsi
            self.urutan_fungsi.append(fungsi)
        if "utama" not in self.fungsi:
            raise GalatKompilasi(
                f"Surah '{nama_surah}' tidak memiliki ayat utama")
        for fungsi in self.urutan_fungsi:
            for param in fungsi.parameter:
                self.nama_c(param, fungsi.baris)
                if param in self.fungsi:
                    raise GalatKompilasi(
                        f"Parameter '{param}' pada ayat "
                        f"'{fungsi.nama}' sama dengan nama ayat; "
                        "subset ke-C menolak nama yang bertabrakan",
                        fungsi.baris)
            if fungsi.nama != "utama" and fungsi.ada_kembali_nilai \
                    and fungsi.ada_kembali_kosong:
                raise GalatKompilasi(
                    f"Ayat '{fungsi.nama}' mencampur kembali bernilai "
                    "dan kembali kosong; subset ke-C menuntut satu "
                    "bentuk (di interpreter yang kosong menghasilkan "
                    "'kosong', yang tidak ada padanannya di subset)",
                    fungsi.baris)

        self.simpulkan_jenis()
        definisi = [self.bangkitkan_fungsi(f) for f in self.urutan_fungsi]
        return self.rakit(nama_sumber, nama_surah, definisi)

    def rakit(self, nama_sumber, nama_surah, definisi):
        niat_aman = self.niat.replace("*/", "* /").replace("\n", " ")
        bagian = [
            "/* Dihasilkan oleh sistem/ke-c/kompilasi.py dari "
            f"{nama_sumber} — jangan diedit langsung. */",
            "/* bismillah */",
            f"/* niat: {niat_aman} */",
            f"/* surah {nama_surah}: ayat utama -> ayat_utama(), "
            "dipanggil main() */",
            "",
            RUNTIME_C.rstrip("\n"),
            "",
            "/* Prototipe ayat pengguna (rekursi & saling panggil) */",
        ]
        for fungsi in self.urutan_fungsi:
            bagian.append(f"static {self.tanda_tangan_c(fungsi)};")
        bagian.append("")
        for teks_definisi in definisi:
            bagian.extend(teks_definisi)
            bagian.append("")
        bagian.append("int main(void)")
        bagian.append("{")
        if self.cetak_niat:
            bagian.append(
                f"    printf(\"%s\\n\", {literal_c('Niat: ' + self.niat, 1)});")
        bagian.append("    ayat_utama();")
        bagian.append("    hisab_cetak();")
        bagian.append("    return 0;")
        bagian.append("}")
        bagian.append("")
        return "\n".join(bagian)

    def tanda_tangan_c(self, fungsi):
        if fungsi.parameter:
            parameter = ", ".join(
                f"{jenis_c(jenis)} {self.nama_c(nama, fungsi.baris)}"
                for nama, jenis in zip(fungsi.parameter,
                                       fungsi.jenis_param))
        else:
            parameter = "void"
        kembali = KOSONG if fungsi.nama == "utama" \
            else fungsi.jenis_kembali
        return f"{jenis_c(kembali)} {fungsi.nama_c}({parameter})"

    def bangkitkan_fungsi(self, fungsi):
        self.fungsi_saat_ini = fungsi
        self.lingkungan = {
            nama: Variabel(jenis, False, True)
            for nama, jenis in zip(fungsi.parameter, fungsi.jenis_param)
        }
        self.badan = []
        self.kedalaman_ulangi = 0
        self.boleh_angkat = True
        self.tumpukan_awalan = []
        kembali = KOSONG if fungsi.nama == "utama" \
            else fungsi.jenis_kembali
        if kembali != KOSONG and not selalu_kembali(fungsi.badan):
            raise GalatKompilasi(
                f"Ayat '{fungsi.nama}' bisa selesai tanpa kembali "
                "bernilai; subset ke-C menuntut kembali di semua "
                "jalur (akhiri dengan kembali, atau jika/selain yang "
                "semuanya kembali)", fungsi.baris)
        self.tulis(
            f"if (++kedalaman_ayat > {BATAS_REKURSI}LL) {{ "
            f"galat_runtime(\"Rekursi ayat terlalu dalam (batas "
            f"{BATAS_REKURSI} panggilan bersarang); program "
            f"dihentikan\", {fungsi.baris}LL); }}", 1)
        self.pernyataan_blok(fungsi.badan, 1)
        self.tulis("kedalaman_ayat--;", 1)
        if kembali != KOSONG:
            # Tak tercapai bila selalu_kembali terbukti; penutup agar
            # cc tidak mengeluh fungsi bernilai tanpa return.
            self.tulis(f"return {nilai_kembali_c(kembali)};", 1)
        deklarasi = []
        for nama, var in self.lingkungan.items():
            if nama in fungsi.parameter:
                continue
            deklarasi.append(
                f"    {jenis_c(var.jenis)} "
                f"{self.nama_c(nama, fungsi.baris)} = "
                f"{nilai_awal_c(var.jenis)};")
        return ([f"static {self.tanda_tangan_c(fungsi)}", "{"]
                + deklarasi + self.badan + ["}"])

    # -- penyimpulan jenis tanda tangan ayat ---------------------------
    # Jenis parameter dan nilai kembali ayat pengguna tidak ditulis di
    # sumber, jadi disimpulkan dari pemakaian di badan ayat dan dari
    # tempat pemanggilan, diulang sampai titik tetap (rekursi dan
    # saling panggil ikut terbawa). Penyimpulan ini longgar: ia tidak
    # pernah menolak program — penolakan adalah tugas pembangkit kode
    # yang memeriksa jenis akhir. Yang tidak tersimpulkan (parameter
    # tak terpakai, hanya dipakai sebagai kondisi, dsb.) dianggap
    # angka; pemanggilan dengan jenis lain lalu ditolak pembangkit
    # kode dengan pesan yang menyebut jenisnya.
    def simpulkan_jenis(self):
        for fungsi in self.urutan_fungsi:
            fungsi.lokal = {nama: None for nama in fungsi.parameter}
        for _ in range(100):
            sebelum = self._potret_simpulan()
            for fungsi in self.urutan_fungsi:
                # Jenis parameter dari tempat pemanggilan (ditulis
                # _simpulkan_panggil) ikut masuk lingkungan lokal.
                for nama, jenis in zip(fungsi.parameter,
                                       fungsi.jenis_param):
                    self._tetapkan_simpulan(fungsi.lokal, nama, jenis)
                self._simpulkan_blok(fungsi.badan, fungsi.lokal, fungsi)
                fungsi.jenis_param = [fungsi.lokal[nama]
                                      for nama in fungsi.parameter]
            if self._potret_simpulan() == sebelum:
                break
        for fungsi in self.urutan_fungsi:
            fungsi.jenis_param = [jenis or ANGKA
                                  for jenis in fungsi.jenis_param]
            if fungsi.nama == "utama" or not fungsi.ada_kembali_nilai:
                fungsi.jenis_kembali = KOSONG
            elif fungsi.jenis_kembali is None:
                fungsi.jenis_kembali = ANGKA

    def _potret_simpulan(self):
        return tuple(
            (f.nama, tuple(f.jenis_param), f.jenis_kembali,
             tuple(sorted(f.lokal.items())))
            for f in self.urutan_fungsi)

    @staticmethod
    def _tetapkan_simpulan(env, nama, jenis):
        if jenis is None:
            return
        ada = env.get(nama)
        if ada is None:
            env[nama] = jenis
        elif ada == KAMUS_BELUM and adalah_kamus(jenis):
            env[nama] = jenis
        # Konflik jenis dibiarkan: pembangkit kode yang menolaknya
        # dengan pesan dan baris yang tepat.

    @staticmethod
    def _paksa_simpulan(env, node, jenis):
        """Node nama yang jenisnya belum diketahui menerima jenis dari
        konteks pemakaiannya (mis. parameter yang dibandingkan dengan
        teks adalah teks)."""
        if node[0] == "nama" and jenis is not None \
                and env.get(node[2]) is None and node[2] in env:
            env[node[2]] = jenis

    def _simpulkan_blok(self, blok, env, fungsi):
        for pernyataan in blok:
            self._simpulkan_pernyataan(pernyataan, env, fungsi)

    def _simpulkan_pernyataan(self, node, env, fungsi):
        jenis = node[0]
        if jenis in ("amanah", "tugas"):
            nama, expr = node[2], node[3]
            jenis_expr = self._simpulkan_expr(expr, env, fungsi,
                                              env.get(nama))
            self._paksa_simpulan(env, expr, env.get(nama))
            self._tetapkan_simpulan(env, nama, jenis_expr)
        elif jenis == "tugas_indeks":
            _, _, nama, kunci, expr = node
            jenis_kunci = self._simpulkan_expr(kunci, env, fungsi)
            jenis_nilai = self._simpulkan_expr(expr, env, fungsi)
            wadah = env.get(nama)
            if wadah is None and nama in env:
                if jenis_kunci == TEKS and jenis_nilai is not None \
                        and jenis_nilai in (ANGKA, TEKS, BENAR):
                    env[nama] = kamus_dari_nilai(jenis_nilai)
                elif jenis_kunci in (ANGKA, BENAR) \
                        and jenis_nilai in (ANGKA, TEKS):
                    env[nama] = DAFTAR_ANGKA if jenis_nilai == ANGKA \
                        else DAFTAR_TEKS
            elif wadah == KAMUS_BELUM and jenis_nilai in (ANGKA, TEKS,
                                                          BENAR):
                env[nama] = kamus_dari_nilai(jenis_nilai)
            elif wadah is not None:
                elemen = elemen_daftar(wadah) or nilai_kamus(wadah)
                self._paksa_simpulan(env, expr, elemen)
                if jenis_kunci is None:
                    self._paksa_simpulan(
                        env, kunci,
                        TEKS if adalah_kamus(wadah) else ANGKA)
        elif jenis == "kembali":
            if node[2] is not None and fungsi.nama != "utama":
                jenis_expr = self._simpulkan_expr(
                    node[2], env, fungsi, fungsi.jenis_kembali)
                self._paksa_simpulan(env, node[2], fungsi.jenis_kembali)
                if fungsi.jenis_kembali is None:
                    fungsi.jenis_kembali = jenis_expr
                elif fungsi.jenis_kembali == KAMUS_BELUM \
                        and adalah_kamus(jenis_expr or ""):
                    fungsi.jenis_kembali = jenis_expr
        elif jenis == "jika":
            for kondisi, badan in node[2]:
                self._simpulkan_expr(kondisi, env, fungsi)
                self._simpulkan_blok(badan, env, fungsi)
            if node[3] is not None:
                self._simpulkan_blok(node[3], env, fungsi)
        elif jenis == "ulangi_kali":
            self._simpulkan_expr(node[2], env, fungsi)
            self._paksa_simpulan(env, node[2], ANGKA)
            self._simpulkan_blok(node[3], env, fungsi)
        elif jenis == "ulangi_selama":
            self._simpulkan_expr(node[2], env, fungsi)
            self._simpulkan_blok(node[3], env, fungsi)
        elif jenis == "ulangi_dalam":
            _, _, nama, wadah_expr, badan = node
            jenis_wadah = self._simpulkan_expr(wadah_expr, env, fungsi)
            elemen = elemen_daftar(jenis_wadah or "")
            if adalah_kamus(jenis_wadah or ""):
                elemen = TEKS
            self._tetapkan_simpulan(env, nama, elemen)
            self._simpulkan_blok(badan, env, fungsi)
            # Elemen angka hanya mungkin dari daftar angka (kunci
            # kamus selalu teks), jadi wadah yang belum diketahui
            # bisa dipastikan dari pemakaian variabel ulangnya.
            if jenis_wadah is None and env.get(nama) == ANGKA:
                self._paksa_simpulan(env, wadah_expr, DAFTAR_ANGKA)
        elif jenis == "expr":
            self._simpulkan_expr(node[2], env, fungsi)
        # ayat bersarang/kelas/impor/tawakkal/berhenti/lanjut: tidak
        # menyumbang jenis (yang di luar subset ditolak belakangan).

    def _simpulkan_expr(self, node, env, fungsi, konteks=None):
        jenis_node = node[0]
        if jenis_node == "angka":
            return ANGKA
        if jenis_node == "teks":
            return TEKS
        if jenis_node == "benar":
            return BENAR
        if jenis_node == "nama":
            return env.get(node[2])
        if jenis_node == "daftar":
            elemen = node[2]
            if not elemen:
                return konteks if konteks in (DAFTAR_ANGKA, DAFTAR_TEKS) \
                    else DAFTAR_ANGKA
            jenis_elemen = [self._simpulkan_expr(e, env, fungsi)
                            for e in elemen]
            if TEKS in jenis_elemen:
                target, hasil = TEKS, DAFTAR_TEKS
            elif ANGKA in jenis_elemen or BENAR in jenis_elemen:
                target, hasil = ANGKA, DAFTAR_ANGKA
            else:
                return None
            for e, je in zip(elemen, jenis_elemen):
                if je is None:
                    self._paksa_simpulan(env, e, target)
            return hasil
        if jenis_node == "kamus":
            pasangan = node[2]
            if not pasangan:
                return konteks if adalah_kamus(konteks or "") \
                    else KAMUS_BELUM
            jenis_nilai = []
            for kunci, nilai in pasangan:
                self._simpulkan_expr(kunci, env, fungsi)
                self._paksa_simpulan(env, kunci, TEKS)
                jenis_nilai.append(
                    self._simpulkan_expr(nilai, env, fungsi))
            if TEKS in jenis_nilai:
                target = TEKS
            elif ANGKA in jenis_nilai:
                target = ANGKA
            elif BENAR in jenis_nilai:
                target = BENAR
            else:
                return KAMUS_BELUM
            for (_, nilai), jn in zip(pasangan, jenis_nilai):
                if jn is None:
                    self._paksa_simpulan(env, nilai, target)
            return kamus_dari_nilai(target)
        if jenis_node == "indeks":
            wadah, kunci = node[2], node[3]
            jenis_wadah = self._simpulkan_expr(wadah, env, fungsi)
            jenis_kunci = self._simpulkan_expr(kunci, env, fungsi)
            if jenis_wadah in (DAFTAR_ANGKA, DAFTAR_TEKS):
                self._paksa_simpulan(env, kunci, ANGKA)
                return elemen_daftar(jenis_wadah)
            if adalah_kamus(jenis_wadah or ""):
                self._paksa_simpulan(env, kunci, TEKS)
                return nilai_kamus(jenis_wadah) or konteks
            if jenis_wadah == TEKS:
                return TEKS
            if jenis_wadah is None:
                if jenis_kunci == TEKS:
                    self._paksa_simpulan(
                        env, wadah,
                        konteks and kamus_dari_nilai(konteks)
                        if konteks in (ANGKA, TEKS, BENAR)
                        else KAMUS_BELUM)
                    return konteks
                if jenis_kunci in (ANGKA, BENAR) \
                        and konteks in (ANGKA, TEKS):
                    self._paksa_simpulan(
                        env, wadah,
                        DAFTAR_ANGKA if konteks == ANGKA else DAFTAR_TEKS)
                    return konteks
            return konteks
        if jenis_node == "negatif":
            self._simpulkan_expr(node[2], env, fungsi)
            self._paksa_simpulan(env, node[2], ANGKA)
            return ANGKA
        if jenis_node == "tidak":
            self._simpulkan_expr(node[2], env, fungsi)
            return BENAR
        if jenis_node in ("dan", "atau"):
            self._simpulkan_expr(node[2], env, fungsi)
            self._simpulkan_expr(node[3], env, fungsi)
            return BENAR
        if jenis_node == "hitung":
            _, _, op, kiri, kanan = node
            jenis_kiri = self._simpulkan_expr(kiri, env, fungsi)
            jenis_kanan = self._simpulkan_expr(
                kanan, env, fungsi,
                jenis_kiri if jenis_kiri in (DAFTAR_ANGKA, DAFTAR_TEKS)
                else None)
            if op == "+" and TEKS in (jenis_kiri, jenis_kanan):
                return TEKS
            if op == "+" and jenis_kiri in (DAFTAR_ANGKA, DAFTAR_TEKS) \
                    and jenis_kanan in (jenis_kiri, None):
                self._paksa_simpulan(env, kanan, jenis_kiri)
                return jenis_kiri
            if op == "+" and jenis_kanan in (DAFTAR_ANGKA, DAFTAR_TEKS) \
                    and jenis_kiri is None:
                self._paksa_simpulan(env, kiri, jenis_kanan)
                return jenis_kanan
            for operand, jo in ((kiri, jenis_kiri), (kanan, jenis_kanan)):
                if jo is None:
                    self._paksa_simpulan(env, operand, ANGKA)
            return ANGKA
        if jenis_node == "banding":
            kiri, kanan = node[3], node[4]
            jenis_kiri = self._simpulkan_expr(kiri, env, fungsi)
            jenis_kanan = self._simpulkan_expr(
                kanan, env, fungsi,
                jenis_kiri if jenis_kiri in JENIS_WADAH else None)
            if jenis_kiri is None and jenis_kanan is not None:
                self._paksa_simpulan(env, kiri, jenis_kanan)
            if jenis_kanan is None and jenis_kiri is not None:
                self._paksa_simpulan(env, kanan, jenis_kiri)
            return BENAR
        if jenis_node == "panggil":
            return self._simpulkan_panggil(node, env, fungsi, konteks)
        return None

    def _simpulkan_panggil(self, node, env, fungsi, konteks):
        _, _, fungsi_node, argumen = node
        if fungsi_node[0] == "nama":
            nama = fungsi_node[2]
            if nama == "teks":
                for arg in argumen:
                    self._simpulkan_expr(arg, env, fungsi)
                return TEKS
            if nama == "panjang":
                for arg in argumen:
                    self._simpulkan_expr(arg, env, fungsi)
                return ANGKA
            if nama == "tabayyun":
                for arg in argumen:
                    self._simpulkan_expr(arg, env, fungsi)
                return BENAR
            if nama == "ucap":
                for arg in argumen:
                    self._simpulkan_expr(arg, env, fungsi)
                return KOSONG
            if nama == "tambah" and len(argumen) == 2:
                jenis_nilai = self._simpulkan_expr(argumen[1], env, fungsi)
                konteks_daftar = None
                if jenis_nilai == TEKS:
                    konteks_daftar = DAFTAR_TEKS
                elif jenis_nilai in (ANGKA, BENAR):
                    konteks_daftar = DAFTAR_ANGKA
                jenis_daftar = self._simpulkan_expr(
                    argumen[0], env, fungsi, konteks_daftar or konteks)
                self._paksa_simpulan(env, argumen[0],
                                     konteks_daftar or konteks)
                elemen = elemen_daftar(jenis_daftar or "")
                if elemen is not None:
                    self._paksa_simpulan(env, argumen[1], elemen)
                return jenis_daftar or konteks_daftar or konteks
            if nama in self.fungsi:
                dipanggil = self.fungsi[nama]
                for i, arg in enumerate(argumen):
                    jenis_param = dipanggil.jenis_param[i] \
                        if i < len(dipanggil.jenis_param) else None
                    jenis_arg = self._simpulkan_expr(
                        arg, env, fungsi, jenis_param)
                    self._paksa_simpulan(env, arg, jenis_param)
                    if i < len(dipanggil.jenis_param) \
                            and dipanggil.jenis_param[i] is None:
                        dipanggil.jenis_param[i] = jenis_arg
                    elif i < len(dipanggil.jenis_param) \
                            and dipanggil.jenis_param[i] == KAMUS_BELUM \
                            and adalah_kamus(jenis_arg or ""):
                        dipanggil.jenis_param[i] = jenis_arg
                if konteks is not None \
                        and dipanggil.jenis_kembali is None \
                        and dipanggil.ada_kembali_nilai:
                    dipanggil.jenis_kembali = konteks
                return dipanggil.jenis_kembali or konteks
        for arg in argumen:
            self._simpulkan_expr(arg, env, fungsi)
        return None

    # -- lingkungan -------------------------------------------------------
    def salin_lingkungan(self):
        return {nama: var.salin()
                for nama, var in self.lingkungan.items()}

    def gabung_cabang(self, lingkungan_cabang, ada_selain):
        """Sesudah jika/selain: variabel baru dari cabang mana pun
        terdaftar (jenis harus konsisten antar-cabang); 'pasti' hanya
        bila terisi di semua cabang dan ada selain."""
        sebelum = self.lingkungan
        hasil = {}
        nama_semua = set(sebelum)
        for env in lingkungan_cabang:
            nama_semua |= set(env)
        for nama in nama_semua:
            acuan = sebelum.get(nama)
            for env in lingkungan_cabang:
                var = env.get(nama)
                if var is None:
                    continue
                if acuan is None:
                    acuan = var
                elif var.jenis != acuan.jenis:
                    # Kamus belum menyerap jenis kamus yang diketahui.
                    if acuan.jenis == KAMUS_BELUM \
                            and adalah_kamus(var.jenis):
                        acuan = Variabel(var.jenis, acuan.amanah,
                                         acuan.pasti, acuan.beku)
                    elif not (var.jenis == KAMUS_BELUM
                              and adalah_kamus(acuan.jenis)):
                        raise GalatKompilasi(
                            f"Variabel '{nama}' berjenis {acuan.jenis} "
                            f"di satu cabang dan {var.jenis} di cabang "
                            "lain; subset ke-C menuntut satu jenis tetap")
                elif var.amanah != acuan.amanah:
                    raise GalatKompilasi(
                        f"Variabel '{nama}' amanah di satu cabang "
                        "tetapi tidak di cabang lain")
            pasti_sebelum = sebelum[nama].pasti if nama in sebelum else False
            if ada_selain and all(
                    nama in env and env[nama].pasti
                    for env in lingkungan_cabang):
                pasti = True
            else:
                pasti = pasti_sebelum
            beku = all(env[nama].beku for env in lingkungan_cabang
                       if nama in env)
            hasil[nama] = Variabel(acuan.jenis, acuan.amanah, pasti, beku)
        self.lingkungan = hasil

    def gabung_ulangi(self, lingkungan_badan):
        """Sesudah ulangi: deklarasi baru di badan terdaftar, tetapi
        'pasti' tidak bertambah (badan bisa jalan nol kali)."""
        for nama, var in lingkungan_badan.items():
            if nama not in self.lingkungan:
                self.lingkungan[nama] = Variabel(
                    var.jenis, var.amanah, False, var.beku)
            elif self.lingkungan[nama].jenis != var.jenis:
                if self.lingkungan[nama].jenis == KAMUS_BELUM \
                        and adalah_kamus(var.jenis):
                    self.lingkungan[nama].jenis = var.jenis
                elif not (var.jenis == KAMUS_BELUM
                          and adalah_kamus(self.lingkungan[nama].jenis)):
                    raise GalatKompilasi(
                        f"Variabel '{nama}' berubah jenis di dalam "
                        "ulangi")
                if self.lingkungan[nama].beku != var.beku:
                    self.lingkungan[nama].beku = False
            elif self.lingkungan[nama].beku != var.beku:
                self.lingkungan[nama].beku = False

    # -- pernyataan ---------------------------------------------------------
    def pernyataan_blok(self, blok, indentasi):
        for pernyataan in blok:
            self.pernyataan(pernyataan, indentasi)

    def pernyataan(self, node, indentasi):
        """Satu pernyataan, dengan bingkai angkatan: panggilan/indeks
        di dalamnya diangkat menjadi pernyataan sementara tepat
        sebelum pernyataan ini (urutan evaluasi kiri-ke-kanan)."""
        tanda = len(self.badan)
        bingkai = []
        self.tumpukan_awalan.append(bingkai)
        indentasi_lama = self.indentasi_awalan
        self.indentasi_awalan = indentasi
        try:
            self.pernyataan_dalam(node, indentasi)
        finally:
            self.tumpukan_awalan.pop()
            self.indentasi_awalan = indentasi_lama
        if bingkai:
            self.badan[tanda:tanda] = bingkai

    def kondisi_dengan_awalan(self, expr, indentasi_awalan):
        """Kondisi jika/ulangi selama: angkatannya dikumpulkan
        terpisah agar bisa ditaruh di tempat yang dievaluasi tepat
        pada waktunya (sebelum if, di dalam else, atau di awal tiap
        putaran while)."""
        bingkai = []
        self.tumpukan_awalan.append(bingkai)
        indentasi_lama = self.indentasi_awalan
        self.indentasi_awalan = indentasi_awalan
        try:
            kode = self.kondisi(expr)
        finally:
            self.tumpukan_awalan.pop()
            self.indentasi_awalan = indentasi_lama
        return bingkai, kode

    def pernyataan_dalam(self, node, indentasi):
        jenis = node[0]
        baris = node[1]
        if jenis in ("amanah", "tugas"):
            self.pernyataan_tugas(node, indentasi)
        elif jenis == "tugas_indeks":
            self.pernyataan_tugas_indeks(node, indentasi)
        elif jenis == "jika":
            self.pernyataan_jika(node, indentasi)
        elif jenis == "ulangi_kali":
            _, _, jumlah, badan = node
            kode_jumlah = self.ekspresi_jenis(jumlah, ANGKA,
                                              "'ulangi ... kali'",
                                              boleh_benar=True)
            batas = self.sementara("batas")
            indeks = self.sementara("i")
            self.tulis("{", indentasi)
            self.tulis(
                f"long long {batas} = pecahan_ke_bulat_ketat("
                f"{kode_jumlah}, {node[1]}LL);",
                indentasi + 1)
            self.tulis(
                f"for (long long {indeks} = 0; {indeks} < {batas}; "
                f"{indeks}++) {{", indentasi + 1)
            self.badan_ulangi(badan, indentasi + 2)
            self.tulis("}", indentasi + 1)
            self.tulis("}", indentasi)
        elif jenis == "ulangi_selama":
            _, _, kondisi, badan = node
            awalan, kode_kondisi = self.kondisi_dengan_awalan(
                kondisi, indentasi + 1)
            self.tulis("while (1) {", indentasi)
            self.badan.extend(awalan)
            self.tulis(f"if (!({kode_kondisi})) break;", indentasi + 1)
            self.badan_ulangi(badan, indentasi + 1)
            self.tulis("}", indentasi)
        elif jenis == "ulangi_dalam":
            self.pernyataan_ulangi_dalam(node, indentasi)
        elif jenis == "berhenti":
            if self.kedalaman_ulangi == 0:
                raise GalatKompilasi(
                    "'berhenti' di luar ulangi", baris)
            self.tulis("break;", indentasi)
        elif jenis == "lanjut":
            if self.kedalaman_ulangi == 0:
                raise GalatKompilasi("'lanjut' di luar ulangi", baris)
            self.tulis("continue;", indentasi)
        elif jenis == "kembali":
            self.pernyataan_kembali(node, indentasi)
        elif jenis == "expr":
            self.pernyataan_ekspresi(node[2], indentasi)
        elif jenis == "ayat":
            self.tolak(f"ayat bersarang '{node[2]}'", baris,
                       "tanpa closure di subset ke-C; ayat pengguna "
                       "hanya di tingkat surah")
        elif jenis == "kelas":
            self.tolak(f"kelas '{node[2]}'", baris)
        elif jenis == "impor":
            self.tolak(f"impor \"{node[2]}\"", baris)
        elif jenis == "tawakkal":
            self.tolak("tawakkal/jika_gagal", baris)
        elif jenis == "tugas_medan":
            self.tolak(f"penugasan medan {node[2]}.{node[3]}", baris)
        else:
            self.tolak(f"pernyataan '{jenis}'", baris)

    def badan_ulangi(self, badan, indentasi):
        lingkungan_sebelum = self.lingkungan
        self.lingkungan = self.salin_lingkungan()
        self.kedalaman_ulangi += 1
        try:
            self.pernyataan_blok(badan, indentasi)
        finally:
            self.kedalaman_ulangi -= 1
        lingkungan_badan = self.lingkungan
        self.lingkungan = lingkungan_sebelum
        self.gabung_ulangi(lingkungan_badan)

    def periksa_nama_variabel(self, nama, baris):
        if nama in self.fungsi:
            raise GalatKompilasi(
                f"Variabel '{nama}' sama dengan nama ayat; subset "
                "ke-C menolak nama yang bertabrakan", baris)
        return self.nama_c(nama, baris)

    def pernyataan_tugas(self, node, indentasi):
        if node[0] == "amanah":
            _, baris, nama, expr, _wajib_halal = node
            # amanah: halal diterima apa adanya: di subset ini tidak
            # ada sumber data haram (tanpa berkas/jaringan/masukan),
            # jadi syarat halal selalu terpenuhi secara semantik.
            amanah_baru = True
        else:
            _, baris, nama, expr = node
            amanah_baru = False
        c = self.periksa_nama_variabel(nama, baris)
        ada = self.lingkungan.get(nama)
        if ada is not None and ada.amanah:
            raise GalatKompilasi(
                f"'{nama}' adalah amanah dan tidak boleh diubah", baris)
        if amanah_baru and ada is not None:
            raise GalatKompilasi(
                f"'{nama}' sudah dideklarasikan", baris)

        jenis_expr, kode = self.ekspresi(
            expr, konteks=ada.jenis if ada is not None else None)
        if ada is not None and not cocok(ada.jenis, jenis_expr):
            raise GalatKompilasi(
                f"Variabel '{nama}' berjenis {ada.jenis}, tidak bisa "
                f"diisi {jenis_expr} (subset ke-C: satu variabel satu "
                "jenis tetap)", baris)
        jenis_akhir = jenis_expr
        if ada is not None and adalah_kamus(ada.jenis) \
                and ada.jenis != KAMUS_BELUM:
            jenis_akhir = ada.jenis
        beku = False
        if amanah_baru and jenis_akhir in JENIS_WADAH:
            # Amanah membekukan salinan mendalam (elemen subset
            # skalar, jadi salinan wadah cukup): aslinya tetap bisa
            # diubah, titipannya tidak — termasuk lewat alias.
            pembeku = {DAFTAR_ANGKA: "daftar_angka_bekukan",
                       DAFTAR_TEKS: "daftar_teks_bekukan"}.get(
                           jenis_akhir, "kamus_bekukan")
            kode = f"{pembeku}({kode}, {baris}LL)"
            beku = True
        elif expr[0] == "nama":
            sumber = self.lingkungan.get(expr[2])
            beku = bool(sumber and sumber.beku)
        self.lingkungan[nama] = Variabel(
            jenis_akhir, amanah_baru or (ada.amanah if ada else False),
            True, beku)
        self.tulis(f"{c} = {kode};", indentasi)

    def pernyataan_tugas_indeks(self, node, indentasi):
        _, baris, nama, kunci_expr, expr = node
        var = self.lingkungan.get(nama)
        if var is None or not var.pasti:
            raise GalatKompilasi(
                f"Variabel '{nama}' belum dideklarasikan", baris)
        if var.amanah or var.beku:
            raise GalatKompilasi(
                f"Isi '{nama}' adalah amanah beku dan tidak boleh "
                "diubah, termasuk lewat alias", baris)
        c = self.nama_c(nama, baris)
        if var.jenis in (DAFTAR_ANGKA, DAFTAR_TEKS):
            elemen = elemen_daftar(var.jenis)
            jenis_kunci, kode_kunci = self.ekspresi(kunci_expr)
            if jenis_kunci not in (ANGKA, BENAR):
                raise GalatKompilasi(
                    f"Indeks daftar harus angka, diberikan "
                    f"{jenis_kunci}", kunci_expr[1])
            kode_kunci = self.ke_angka(jenis_kunci, kode_kunci)
            jenis_nilai, kode_nilai = self.ekspresi(expr, konteks=elemen)
            if not cocok(elemen, jenis_nilai):
                raise GalatKompilasi(
                    f"Elemen '{nama}' berjenis {elemen}, tidak bisa "
                    f"diisi {jenis_nilai}", expr[1])
            fungsi = "daftar_angka_taruh" if var.jenis == DAFTAR_ANGKA \
                else "daftar_teks_taruh"
            self.tulis(
                f"{fungsi}({c}, {kode_kunci}, {kode_nilai}, {baris}LL);",
                indentasi)
            return
        if adalah_kamus(var.jenis):
            jenis_kunci, kode_kunci = self.ekspresi(kunci_expr)
            if jenis_kunci != TEKS:
                self.tolak(
                    f"kunci kamus berjenis {jenis_kunci}", kunci_expr[1],
                    "kamus subset hanya berkunci teks")
            elemen = nilai_kamus(var.jenis)
            jenis_nilai, kode_nilai = self.ekspresi(expr, konteks=elemen)
            if jenis_nilai not in (ANGKA, TEKS, BENAR):
                self.tolak(
                    f"nilai kamus berjenis {jenis_nilai}", expr[1],
                    "nilai kamus subset hanya angka/teks/benar "
                    "(tanpa kamus/daftar bersarang)")
            if elemen is None:
                elemen = jenis_nilai
                var.jenis = kamus_dari_nilai(elemen)
            elif not cocok(elemen, jenis_nilai):
                raise GalatKompilasi(
                    f"Nilai kamus '{nama}' berjenis {elemen}, tidak "
                    f"bisa diisi {jenis_nilai} (kamus subset homogen)",
                    expr[1])
            fungsi = {ANGKA: "kamus_taruh_angka",
                      TEKS: "kamus_taruh_teks",
                      BENAR: "kamus_taruh_benar"}[elemen]
            self.tulis(
                f"{fungsi}({c}, {kode_kunci}, {kode_nilai}, {baris}LL);",
                indentasi)
            return
        self.tolak(f"penugasan indeks {nama}[...] pada {var.jenis}",
                   baris, "hanya daftar/kamus yang bisa diisi per kunci")

    def pernyataan_kembali(self, node, indentasi):
        _, baris, expr = node
        fungsi = self.fungsi_saat_ini
        if fungsi.nama == "utama":
            if expr is not None:
                # Nilai kembali utama dibuang interpreter; tetap
                # dievaluasi (efek sampingnya jalan).
                if self.panggil_tanpa_nilai(expr, indentasi):
                    pass
                else:
                    _, kode = self.ekspresi(expr)
                    self.tulis(f"(void)({kode});", indentasi)
            self.tulis("kedalaman_ayat--;", indentasi)
            self.tulis("return;", indentasi)
            return
        if fungsi.jenis_kembali == KOSONG:
            if expr is not None:
                # Tidak tercapai: ada_kembali_nilai akan membuatnya
                # bernilai. Jaga-jaga agar pesannya tetap jelas.
                raise GalatKompilasi(
                    f"Ayat '{fungsi.nama}' kembali tanpa nilai di "
                    "tempat lain", baris)
            self.tulis("kedalaman_ayat--;", indentasi)
            self.tulis("return;", indentasi)
            return
        if expr is None:
            raise GalatKompilasi(
                f"Ayat '{fungsi.nama}' kembali kosong padahal "
                "kembali bernilai di tempat lain", baris)
        jenis_expr, kode = self.ekspresi(
            expr, konteks=fungsi.jenis_kembali)
        if not cocok(fungsi.jenis_kembali, jenis_expr):
            raise GalatKompilasi(
                f"Ayat '{fungsi.nama}' kembali {jenis_expr}, tetapi "
                f"jenis kembalinya {fungsi.jenis_kembali} (satu ayat "
                "satu jenis kembali di subset ke-C)", baris)
        self.tulis("kedalaman_ayat--;", indentasi)
        self.tulis(f"return {kode};", indentasi)

    def pernyataan_jika(self, node, indentasi):
        _, _baris, cabang, selain = node
        lingkungan_sebelum = self.lingkungan
        lingkungan_cabang = []
        self.jika_rekursif(cabang, selain, indentasi,
                           lingkungan_sebelum, lingkungan_cabang)
        self.lingkungan = lingkungan_sebelum
        self.gabung_cabang(lingkungan_cabang, selain is not None)

    def jika_rekursif(self, cabang, selain, indentasi,
                      lingkungan_sebelum, lingkungan_cabang):
        """selain jika diterjemahkan sebagai else { if ... } bersarang
        agar kondisi cabang berikutnya (dan angkatannya) hanya
        dievaluasi bila cabang sebelumnya salah, seperti interpreter."""
        if not cabang:
            if selain is not None:
                self.lingkungan = self.salin_dari(lingkungan_sebelum)
                self.pernyataan_blok(selain, indentasi)
                lingkungan_cabang.append(self.lingkungan)
            return
        (kondisi, badan), sisa = cabang[0], cabang[1:]
        self.lingkungan = lingkungan_sebelum
        awalan, kode_kondisi = self.kondisi_dengan_awalan(
            kondisi, indentasi)
        self.badan.extend(awalan)
        self.tulis(f"if ({kode_kondisi}) {{", indentasi)
        self.lingkungan = self.salin_dari(lingkungan_sebelum)
        self.pernyataan_blok(badan, indentasi + 1)
        lingkungan_cabang.append(self.lingkungan)
        if sisa or selain is not None:
            self.tulis("} else {", indentasi)
            self.jika_rekursif(sisa, selain, indentasi + 1,
                               lingkungan_sebelum, lingkungan_cabang)
            self.tulis("}", indentasi)
        else:
            self.tulis("}", indentasi)

    @staticmethod
    def salin_dari(lingkungan):
        return {nama: var.salin() for nama, var in lingkungan.items()}

    def pernyataan_ulangi_dalam(self, node, indentasi):
        _, baris, nama, wadah_expr, badan = node
        jenis_wadah, kode_wadah = self.ekspresi(wadah_expr)
        if jenis_wadah == DAFTAR_ANGKA:
            jenis_elemen = ANGKA
        elif jenis_wadah == DAFTAR_TEKS:
            jenis_elemen = TEKS
        elif adalah_kamus(jenis_wadah):
            jenis_elemen = TEKS  # iterasi kamus menghasilkan kunci
        elif jenis_wadah == TEKS:
            self.tolak("ulangi ... dalam teks", baris,
                       "subset mengulang daftar/kamus, bukan huruf teks")
        else:
            self.tolak(
                f"ulangi {nama} dalam {jenis_wadah}", baris,
                "subset hanya mengulang daftar angka/teks atau kamus")
        c = self.periksa_nama_variabel(nama, baris)
        ada = self.lingkungan.get(nama)
        if ada is not None and ada.amanah:
            raise GalatKompilasi(
                f"Variabel ulangi '{nama}' adalah amanah dan tidak "
                "boleh diubah", baris)
        if ada is not None and ada.jenis != jenis_elemen:
            raise GalatKompilasi(
                f"Variabel ulangi '{nama}' berjenis {ada.jenis}, "
                f"elemennya berjenis {jenis_elemen}", baris)

        # Wadah dan panjangnya ditangkap sekali sebelum putaran,
        # seperti interpreter yang memotret daftar elemen/kunci:
        # menugaskan ulang variabel wadah atau menambah kunci kamus
        # di badan tidak mengubah yang sedang diulang.
        wadah = self.sementara("wadah")
        panjang = self.sementara("panjang")
        indeks = self.sementara("i")
        if jenis_wadah == DAFTAR_TEKS:
            kode_panjang = f"{wadah}.panjang"
            kode_elemen = f"{wadah}.elemen[{indeks}]"
        elif jenis_wadah == DAFTAR_ANGKA:
            kode_panjang = f"{wadah}->panjang"
            kode_elemen = f"{wadah}->elemen[{indeks}]"
        else:
            kode_panjang = f"{wadah}->panjang"
            kode_elemen = f"{wadah}->entri[{indeks}].kunci"
        self.tulis("{", indentasi)
        self.tulis(
            f"{jenis_c(jenis_wadah)} {wadah} = {kode_wadah};",
            indentasi + 1)
        self.tulis(f"long long {panjang} = {kode_panjang};", indentasi + 1)
        self.tulis(
            f"for (long long {indeks} = 0; {indeks} < {panjang}; "
            f"{indeks}++) {{", indentasi + 1)
        self.tulis(f"{c} = {kode_elemen};", indentasi + 2)

        lingkungan_sebelum = self.lingkungan
        self.lingkungan = self.salin_lingkungan()
        self.lingkungan[nama] = Variabel(jenis_elemen, False, True)
        self.kedalaman_ulangi += 1
        try:
            self.pernyataan_blok(badan, indentasi + 2)
        finally:
            self.kedalaman_ulangi -= 1
        lingkungan_badan = self.lingkungan
        self.lingkungan = lingkungan_sebelum
        self.gabung_ulangi(lingkungan_badan)
        # Variabel ulangi tetap terdaftar (di interpreter ia bertahan
        # sesudah ulangi), tetapi tidak 'pasti' (wadah bisa kosong).
        if nama not in self.lingkungan:
            self.lingkungan[nama] = Variabel(jenis_elemen, False, False)

        self.tulis("}", indentasi + 1)
        self.tulis("}", indentasi)

    def panggil_tanpa_nilai(self, expr, indentasi):
        """Pernyataan pemanggilan yang hasilnya dibuang: ucap,
        hisab.catat, ayat pengguna (bernilai atau tidak), dan fungsi
        bawaan bernilai. Mengembalikan True bila ditangani."""
        if expr[0] != "panggil":
            return False
        baris = expr[1]
        fungsi, argumen = expr[2], expr[3]
        if fungsi[0] == "nama" and fungsi[2] == "ucap":
            self.ucap(argumen, baris, indentasi)
            return True
        if (fungsi[0] == "atribut" and fungsi[2][0] == "nama"
                and fungsi[2][2] == "hisab" and fungsi[3] == "catat"):
            if len(argumen) != 1:
                raise GalatKompilasi(
                    "hisab.catat() membutuhkan tepat 1 argumen teks",
                    baris)
            kode = self.ekspresi_jenis(argumen[0], TEKS, "hisab.catat()")
            self.tulis(f"hisab_catat({kode});", indentasi)
            return True
        if fungsi[0] == "nama" and fungsi[2] in self.fungsi:
            dipanggil = self.fungsi[fungsi[2]]
            kode_argumen = self.argumen_ayat(dipanggil, argumen, baris)
            self.tulis(
                f"{dipanggil.nama_c}({', '.join(kode_argumen)});",
                indentasi)
            return True
        return False

    def pernyataan_ekspresi(self, expr, indentasi):
        baris = expr[1]
        if expr[0] != "panggil":
            self.tolak("pernyataan ekspresi bukan pemanggilan", baris,
                       "subset hanya pemanggilan sebagai pernyataan")
        if self.panggil_tanpa_nilai(expr, indentasi):
            return
        # Fungsi bawaan bernilai sebagai pernyataan: dievaluasi lalu
        # dibuang, seperti interpreter. Yang di luar subset ditolak
        # oleh ekspresi().
        _, kode = self.ekspresi(expr)
        self.tulis(f"(void)({kode});", indentasi)

    def ucap(self, argumen, baris, indentasi):
        if not argumen:
            self.tulis("putchar('\\n');", indentasi)
            return
        for i, arg in enumerate(argumen):
            if i:
                self.tulis("putchar(' ');", indentasi)
            jenis, kode = self.ekspresi(arg)
            if jenis == ANGKA:
                self.tulis(f"cetak_pecahan({kode});", indentasi)
            elif jenis == BENAR:
                self.tulis(
                    f"fputs({kode} ? \"benar\" : \"salah\", stdout);",
                    indentasi)
            else:
                self.tulis(
                    f"fputs({self.ke_teks(jenis, kode, arg[1])}, stdout);",
                    indentasi)
        self.tulis("putchar('\\n');", indentasi)

    # -- ekspresi ---------------------------------------------------------
    def kondisi(self, expr):
        """Ekspresi apa pun -> kode C int (kebenaran ala interpreter:
        angka != 0, teks/daftar/kamus tidak kosong, benar apa adanya)."""
        jenis, kode = self.ekspresi(expr)
        if jenis == ANGKA:
            return f"({kode}.pembilang != 0)"
        if jenis == TEKS:
            return f"({kode}[0] != '\\0')"
        if jenis == BENAR:
            return f"({kode})"
        if jenis == DAFTAR_TEKS:
            return f"({kode}).panjang != 0"
        if jenis in JENIS_WADAH:
            return f"({kode})->panjang != 0"
        self.tolak(f"kondisi berjenis {jenis}", expr[1])

    def ekspresi_jenis(self, expr, jenis_diminta, konteks,
                       boleh_benar=False):
        jenis, kode = self.ekspresi(expr, konteks=jenis_diminta)
        if boleh_benar and jenis_diminta == ANGKA and jenis == BENAR:
            return self.ke_angka(BENAR, kode)
        if not cocok(jenis_diminta, jenis):
            raise GalatKompilasi(
                f"{konteks} membutuhkan {jenis_diminta}, diberikan "
                f"{jenis}", expr[1])
        return kode

    def ke_teks(self, jenis, kode, baris):
        if jenis == TEKS:
            return kode
        if jenis == ANGKA:
            return f"teks_dari_pecahan({kode})"
        if jenis == BENAR:
            return f"({kode} ? \"benar\" : \"salah\")"
        if jenis == DAFTAR_ANGKA:
            return f"teks_dari_daftar_angka({kode}, {baris}LL)"
        if jenis == DAFTAR_TEKS:
            return f"teks_dari_daftar_teks({kode}, {baris}LL)"
        if adalah_kamus(jenis):
            return f"teks_dari_kamus({kode}, {baris}LL)"
        self.tolak(f"mengubah {jenis} menjadi teks", baris)

    def ekspresi(self, expr, konteks=None):
        """-> (jenis, kode C). konteks adalah jenis yang diharapkan
        tempat pemakaian; hanya dipakai menentukan daftar/kamus
        kosong literal."""
        jenis_node = expr[0]
        baris = expr[1]

        if jenis_node == "angka":
            nilai = expr[2]
            if isinstance(nilai, float):
                self.tolak(f"angka desimal {nilai}", baris,
                           "subset hanya bilangan bulat dan pecahan "
                           "eksak lewat /")
            if abs(nilai) > BATAS_LLONG:
                raise GalatKompilasi(
                    f"Angka {nilai} melampaui 64-bit", baris)
            return ANGKA, f"((Pecahan){{{nilai}LL, 1LL}})"
        if jenis_node == "teks":
            return TEKS, literal_c(expr[2], baris)
        if jenis_node == "benar":
            return BENAR, "1" if expr[2] else "0"
        if jenis_node == "nama":
            nama = expr[2]
            if nama in self.fungsi:
                self.tolak(f"ayat '{nama}' sebagai nilai", baris,
                           "tanpa closure/ayat sebagai nilai di "
                           "subset ke-C; panggil langsung "
                           f"{nama}(...)")
            var = self.lingkungan.get(nama)
            if var is None:
                raise GalatKompilasi(
                    f"Variabel '{nama}' belum dideklarasikan", baris)
            if not var.pasti:
                raise GalatKompilasi(
                    f"Variabel '{nama}' belum tentu terisi di titik "
                    "ini (mungkin hanya diisi di cabang/ulangi yang "
                    "tidak jalan)", baris)
            return var.jenis, self.nama_c(nama, baris)
        if jenis_node == "daftar":
            return self.daftar_literal(expr, konteks)
        if jenis_node == "kamus":
            return self.kamus_literal(expr, konteks)
        if jenis_node == "indeks":
            return self.indeks(expr)
        if jenis_node == "atribut":
            self.tolak(
                f"atribut .{expr[3]}", baris,
                "satu-satunya atribut subset adalah hisab.catat()")
        if jenis_node == "negatif":
            kode = self.ekspresi_jenis(expr[2], ANGKA, "tanda '-'",
                                       boleh_benar=True)
            return ANGKA, f"pecahan_negasi({kode}, {baris}LL)"
        if jenis_node == "tidak":
            return BENAR, f"(!{self.kondisi(expr[2])})"
        if jenis_node in ("dan", "atau"):
            kiri = self.kondisi(expr[2])
            boleh_lama = self.boleh_angkat
            self.boleh_angkat = False
            try:
                kanan = self.kondisi(expr[3])
            finally:
                self.boleh_angkat = boleh_lama
            op = "&&" if jenis_node == "dan" else "||"
            return BENAR, f"({kiri} {op} {kanan})"
        if jenis_node == "hitung":
            return self.hitung(expr)
        if jenis_node == "banding":
            return self.banding(expr)
        if jenis_node == "panggil":
            return self.panggil(expr)
        self.tolak(f"ekspresi '{jenis_node}'", baris)

    def daftar_literal(self, expr, konteks):
        _, baris, elemen = expr
        if not elemen:
            if konteks == DAFTAR_TEKS:
                return DAFTAR_TEKS, \
                    f"daftar_teks_dari(0LL, {baris}LL)"
            return DAFTAR_ANGKA, f"daftar_angka_dari(0LL, {baris}LL)"
        hasil = [self.ekspresi(e) for e in elemen]
        jenis_elemen = [jenis for jenis, _ in hasil]
        if all(jenis == TEKS for jenis in jenis_elemen):
            kode_elemen = [kode for _, kode in hasil]
            return DAFTAR_TEKS, (
                f"daftar_teks_dari({len(elemen)}LL, {baris}LL, "
                + ", ".join(kode_elemen) + ")")
        if all(jenis == ANGKA for jenis in jenis_elemen):
            kode_elemen = [kode for _, kode in hasil]
            return DAFTAR_ANGKA, (
                f"daftar_angka_dari({len(elemen)}LL, {baris}LL, "
                + ", ".join(kode_elemen) + ")")
        self.tolak(
            "daftar campuran/bersarang ("
            + ", ".join(jenis_elemen) + ")", baris,
            "daftar subset homogen: angka semua atau teks semua, "
            "tanpa daftar/kamus di dalamnya")

    def kamus_literal(self, expr, konteks):
        _, baris, pasangan = expr
        if not pasangan:
            jenis = konteks if adalah_kamus(konteks or "") else KAMUS_BELUM
            penanda = {KAMUS_ANGKA: 1, KAMUS_TEKS: 2,
                       KAMUS_BENAR: 3}.get(jenis, 0)
            return jenis, f"kamus_baru({penanda}, {baris}LL)"
        hasil = []
        for kunci, nilai in pasangan:
            jenis_kunci, kode_kunci = self.ekspresi(kunci)
            if jenis_kunci != TEKS:
                self.tolak(f"kunci kamus berjenis {jenis_kunci}",
                           kunci[1],
                           "kamus subset hanya berkunci teks")
            jenis_nilai, kode_nilai = self.ekspresi(nilai)
            if jenis_nilai not in (ANGKA, TEKS, BENAR):
                self.tolak(f"nilai kamus berjenis {jenis_nilai}",
                           nilai[1],
                           "nilai kamus subset hanya angka/teks/benar "
                           "(tanpa kamus/daftar bersarang)")
            hasil.append((jenis_nilai, kode_kunci, kode_nilai))
        jenis_nilai_semua = [h[0] for h in hasil]
        if all(jenis == TEKS for jenis in jenis_nilai_semua):
            target, fungsi = TEKS, "kamus_dari_teks"
        elif all(jenis == ANGKA for jenis in jenis_nilai_semua):
            target, fungsi = ANGKA, "kamus_dari_angka"
        elif all(jenis == BENAR for jenis in jenis_nilai_semua):
            target, fungsi = BENAR, "kamus_dari_benar"
        else:
            self.tolak(
                "kamus campuran jenis nilai ("
                + ", ".join(jenis_nilai_semua) + ")", baris,
                "kamus subset homogen: nilai angka semua, teks semua, "
                "atau benar semua")
        argumen = []
        for jenis_nilai, kode_kunci, kode_nilai in hasil:
            argumen.extend([kode_kunci, kode_nilai])
        return kamus_dari_nilai(target), (
            f"{fungsi}({len(pasangan)}LL, {baris}LL, "
            + ", ".join(argumen) + ")")

    def indeks(self, expr):
        _, baris, wadah_expr, kunci_expr = expr
        jenis_wadah, kode_wadah = self.ekspresi(wadah_expr)
        if jenis_wadah == TEKS:
            self.tolak("pengindeksan teks [...]", baris,
                       "subset mengindeks daftar/kamus, bukan huruf "
                       "teks")
        if jenis_wadah not in JENIS_WADAH:
            self.tolak(f"pengindeksan {jenis_wadah} [...]", baris,
                       "hanya daftar/kamus yang bisa diindeks")
        jenis_kunci, kode_kunci = self.ekspresi(kunci_expr)
        if jenis_wadah in (DAFTAR_ANGKA, DAFTAR_TEKS):
            if jenis_kunci not in (ANGKA, BENAR):
                raise GalatKompilasi(
                    f"Indeks daftar harus angka, diberikan "
                    f"{jenis_kunci}", kunci_expr[1])
            kode_kunci = self.ke_angka(jenis_kunci, kode_kunci)
            elemen = elemen_daftar(jenis_wadah)
            fungsi = "daftar_angka_ambil" \
                if jenis_wadah == DAFTAR_ANGKA else "daftar_teks_ambil"
            kode = f"{fungsi}({kode_wadah}, {kode_kunci}, {baris}LL)"
            return elemen, self.angkat(elemen, kode)
        # Kamus berkunci teks.
        if jenis_kunci != TEKS:
            self.tolak(f"kunci kamus berjenis {jenis_kunci}",
                       kunci_expr[1],
                       "kamus subset hanya berkunci teks")
        elemen = nilai_kamus(jenis_wadah)
        if elemen is None:
            raise GalatKompilasi(
                "Kamus ini belum diketahui jenis nilainya (masih "
                "kosong); isi dulu lewat kamus[\"kunci\"] = ... "
                "sebelum dibaca", baris)
        fungsi = {ANGKA: "kamus_ambil_angka", TEKS: "kamus_ambil_teks",
                  BENAR: "kamus_ambil_benar"}[elemen]
        kode = f"{fungsi}({kode_wadah}, {kode_kunci}, {baris}LL)"
        return elemen, self.angkat(elemen, kode)

    def ke_angka(self, jenis, kode):
        # Di interpreter benar/salah adalah bool Python (subkelas
        # int), jadi benar + 1 == 2 dan benar == 1. Samakan di sini.
        if jenis == BENAR:
            return f"((Pecahan){{{kode}, 1LL}})"
        return kode

    def hitung(self, expr):
        _, baris, op, kiri_node, kanan_node = expr
        jenis_kiri, kode_kiri = self.ekspresi(kiri_node)
        jenis_kanan, kode_kanan = self.ekspresi(
            kanan_node,
            konteks=jenis_kiri if jenis_kiri in (DAFTAR_ANGKA,
                                                 DAFTAR_TEKS) else None)
        if op == "+" and TEKS in (jenis_kiri, jenis_kanan):
            # Seperti interpreter: '+' dengan teks menggabungkan
            # format teks kedua sisi.
            a = self.ke_teks(jenis_kiri, kode_kiri, baris)
            b = self.ke_teks(jenis_kanan, kode_kanan, baris)
            return TEKS, f"gabung_teks({a}, {b}, {baris}LL)"
        if op == "+" and jenis_kiri in (DAFTAR_ANGKA, DAFTAR_TEKS):
            if jenis_kanan != jenis_kiri:
                raise GalatKompilasi(
                    f"Tidak bisa menggabung {jenis_kiri} + "
                    f"{jenis_kanan}", baris)
            fungsi = "daftar_angka_gabung" \
                if jenis_kiri == DAFTAR_ANGKA else "daftar_teks_gabung"
            return jenis_kiri, \
                f"{fungsi}({kode_kiri}, {kode_kanan}, {baris}LL)"
        if jenis_kiri not in (ANGKA, BENAR) or \
                jenis_kanan not in (ANGKA, BENAR):
            raise GalatKompilasi(
                f"Operator '{op}' membutuhkan angka, diberikan "
                f"{jenis_kiri} dan {jenis_kanan}", baris)
        kode_kiri = self.ke_angka(jenis_kiri, kode_kiri)
        kode_kanan = self.ke_angka(jenis_kanan, kode_kanan)
        fungsi = {
            "+": "pecahan_tambah",
            "-": "pecahan_kurang",
            "*": "pecahan_kali",
            "/": "pecahan_bagi",
            "//": "pecahan_bagi_bulat",
            "%": "pecahan_sisa",
        }[op]
        return ANGKA, f"{fungsi}({kode_kiri}, {kode_kanan}, {baris}LL)"

    def banding(self, expr):
        _, baris, op, kiri_node, kanan_node = expr
        jenis_kiri, kode_kiri = self.ekspresi(kiri_node)
        jenis_kanan, kode_kanan = self.ekspresi(
            kanan_node,
            konteks=jenis_kiri if jenis_kiri in JENIS_WADAH else None)
        if jenis_kiri in JENIS_WADAH or jenis_kanan in JENIS_WADAH:
            raise GalatKompilasi(
                f"Tidak bisa membandingkan {jenis_kiri} {op} "
                f"{jenis_kanan} (interpreter juga menolak "
                "perbandingan daftar/kamus)", baris)
        if {jenis_kiri, jenis_kanan} <= {ANGKA, BENAR} and \
                jenis_kiri != jenis_kanan:
            kode_kiri = self.ke_angka(jenis_kiri, kode_kiri)
            kode_kanan = self.ke_angka(jenis_kanan, kode_kanan)
            return BENAR, (f"pecahan_banding({kode_kiri}, "
                           f"{kode_kanan}) {op} 0")
        if jenis_kiri != jenis_kanan:
            raise GalatKompilasi(
                f"Tidak bisa membandingkan {jenis_kiri} {op} "
                f"{jenis_kanan}", baris)
        if jenis_kiri == ANGKA:
            return BENAR, (f"pecahan_banding({kode_kiri}, {kode_kanan}) "
                           f"{op} 0")
        if jenis_kiri == TEKS:
            return BENAR, f"(strcmp({kode_kiri}, {kode_kanan}) {op} 0)"
        if jenis_kiri == BENAR:
            return BENAR, f"({kode_kiri} {op} {kode_kanan})"
        self.tolak(f"membandingkan {jenis_kiri}", baris)

    def nama_panggilan(self, fungsi):
        if fungsi[0] == "nama":
            return f"{fungsi[2]}()"
        if fungsi[0] == "atribut" and fungsi[2][0] == "nama":
            return f"{fungsi[2][2]}.{fungsi[3]}()"
        return "ekspresi"

    def argumen_ayat(self, dipanggil, argumen, baris):
        if len(argumen) != len(dipanggil.parameter):
            raise GalatKompilasi(
                f"Ayat '{dipanggil.nama}' membutuhkan "
                f"{len(dipanggil.parameter)} argumen, diberikan "
                f"{len(argumen)}", baris)
        kode_argumen = []
        for arg, nama_param, jenis_param in zip(
                argumen, dipanggil.parameter, dipanggil.jenis_param):
            jenis_arg, kode_arg = self.ekspresi(arg, konteks=jenis_param)
            if not cocok(jenis_param, jenis_arg):
                raise GalatKompilasi(
                    f"Parameter '{nama_param}' ayat "
                    f"'{dipanggil.nama}' berjenis {jenis_param}, "
                    f"diberikan {jenis_arg}", arg[1])
            kode_argumen.append(kode_arg)
        return kode_argumen

    def panggil(self, expr):
        _, baris, fungsi, argumen = expr
        if fungsi[0] == "nama" and fungsi[2] == "teks":
            if len(argumen) != 1:
                raise GalatKompilasi(
                    "teks() membutuhkan tepat 1 argumen", baris)
            jenis, kode = self.ekspresi(argumen[0])
            return TEKS, self.ke_teks(jenis, kode, baris)
        if fungsi[0] == "nama" and fungsi[2] == "panjang":
            if len(argumen) != 1:
                raise GalatKompilasi(
                    "panjang() membutuhkan tepat 1 argumen", baris)
            jenis, kode = self.ekspresi(argumen[0])
            if jenis == TEKS:
                return ANGKA, \
                    f"((Pecahan){{panjang_teks({kode}), 1LL}})"
            if jenis == DAFTAR_TEKS:
                return ANGKA, f"((Pecahan){{({kode}).panjang, 1LL}})"
            if jenis in JENIS_WADAH:
                return ANGKA, f"((Pecahan){{({kode})->panjang, 1LL}})"
            raise GalatKompilasi(
                f"panjang() hanya untuk teks/daftar/kamus, diberikan "
                f"{jenis}", baris)
        if fungsi[0] == "nama" and fungsi[2] == "tambah":
            return self.tambah(argumen, baris)
        if fungsi[0] == "nama" and fungsi[2] == "tabayyun":
            return BENAR, self.tabayyun(argumen, baris)
        if fungsi[0] == "nama" and fungsi[2] == "ucap":
            self.tolak("ucap() sebagai nilai", baris,
                       "ucap hanya sebagai pernyataan")
        if fungsi[0] == "nama" and fungsi[2] in self.fungsi:
            dipanggil = self.fungsi[fungsi[2]]
            kode_argumen = self.argumen_ayat(dipanggil, argumen, baris)
            if dipanggil.nama == "utama" \
                    or dipanggil.jenis_kembali == KOSONG:
                raise GalatKompilasi(
                    f"Ayat '{dipanggil.nama}' tidak mengembalikan "
                    "nilai, jadi tidak bisa dipakai sebagai nilai "
                    "(panggil sebagai pernyataan)", baris)
            kode = f"{dipanggil.nama_c}({', '.join(kode_argumen)})"
            return dipanggil.jenis_kembali, \
                self.angkat(dipanggil.jenis_kembali, kode)
        self.tolak(f"pemanggilan {self.nama_panggilan(fungsi)}", baris,
                   "fungsi subset hanya ucap/teks/panjang/tambah/"
                   "tabayyun/hisab.catat dan ayat pengguna")

    def tambah(self, argumen, baris):
        """tambah(daftar, nilai) -> daftar BARU; aslinya tidak diubah,
        seperti interpreter. Daftar amanah beku ditolak."""
        if len(argumen) != 2:
            raise GalatKompilasi(
                "tambah() membutuhkan tepat 2 argumen", baris)
        daftar_expr, nilai_expr = argumen
        if daftar_expr[0] == "daftar" and not daftar_expr[2]:
            # Daftar kosong literal: jenisnya mengikuti nilai yang
            # ditambahkan (tambah([], "a") adalah daftar teks).
            jenis_nilai, kode_nilai = self.ekspresi(nilai_expr)
            konteks = DAFTAR_TEKS if jenis_nilai == TEKS \
                else DAFTAR_ANGKA
            jenis_daftar, kode_daftar = self.ekspresi(
                daftar_expr, konteks=konteks)
        else:
            if daftar_expr[0] == "nama":
                var = self.lingkungan.get(daftar_expr[2])
                if var is not None and (var.amanah or var.beku):
                    raise GalatKompilasi(
                        "Daftar ini adalah amanah (beku); tambah() "
                        "ditolak agar alias tidak bisa mengubah "
                        "titipan", baris)
            jenis_daftar, kode_daftar = self.ekspresi(daftar_expr)
            jenis_nilai, kode_nilai = self.ekspresi(nilai_expr)
        elemen = elemen_daftar(jenis_daftar)
        if elemen is None:
            raise GalatKompilasi(
                f"tambah() membutuhkan daftar, diberikan "
                f"{jenis_daftar}", baris)
        if not cocok(elemen, jenis_nilai):
            raise GalatKompilasi(
                f"tambah() ke {jenis_daftar} membutuhkan {elemen}, "
                f"diberikan {jenis_nilai}", nilai_expr[1])
        fungsi = "daftar_angka_tambah" if jenis_daftar == DAFTAR_ANGKA \
            else "daftar_teks_tambah"
        return jenis_daftar, \
            f"{fungsi}({kode_daftar}, {kode_nilai}, {baris}LL)"

    def tabayyun(self, argumen, baris):
        """Subset: tabayyun(nama) pada amanah teks = cek tidak kosong
        (di interpreter: tidak haram dan tidak kosong; teks amanah
        literal tidak pernah haram, jadi setara)."""
        if len(argumen) != 1:
            self.tolak("tabayyun dengan pemeriksa (2 argumen)", baris,
                       "subset hanya tabayyun(nama)")
        arg = argumen[0]
        if arg[0] != "nama":
            self.tolak("tabayyun(<ekspresi>)", baris,
                       "subset hanya tabayyun(nama amanah teks)")
        nama = arg[2]
        var = self.lingkungan.get(nama)
        if var is None or not var.pasti:
            raise GalatKompilasi(
                f"Variabel '{nama}' belum dideklarasikan", arg[1])
        if not (var.amanah and var.jenis == TEKS):
            self.tolak(
                f"tabayyun({nama}) pada {var.jenis}"
                f"{' amanah' if var.amanah else ' bukan amanah'}",
                baris, "subset hanya tabayyun pada amanah teks")
        return f"({self.nama_c(nama, baris)}[0] != '\\0')"

# Runtime C99 yang ditanam di setiap keluaran. Angka adalah pecahan
# eksak ternormalisasi (pembilang/penyebut, penyebut > 0, FPB = 1),
# sama seperti Fraction di interpreter: 1/8 tetap 1/8. Daftar angka
# dan kamus adalah penunjuk ke header heap agar alias berbagi isi
# yang sama seperti interpreter; tambah() menyalin. Memori wadah
# tidak dibebaskan (umur program) — lihat batas di README.
RUNTIME_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>

/* Sebagian fungsi runtime mungkin tidak dipakai program tertentu;
   tandai agar -Wall tetap bersih (GCC/Clang; di kompiler lain
   makro ini kosong dan paling jauh muncul peringatan). */
#if defined(__GNUC__) || defined(__clang__)
#define TANDA_TAK_TERPAKAI __attribute__((unused))
#else
#define TANDA_TAK_TERPAKAI
#endif

/* --- hisab: catatan dikumpulkan, dicetak di akhir program --- */
static const char **hisab_catatan = NULL;
static long long hisab_jumlah = 0;
static long long hisab_kapasitas = 0;

static TANDA_TAK_TERPAKAI void hisab_cetak(void)
{
    long long i;
    if (hisab_jumlah == 0) {
        return;
    }
    printf("=== HISAB ===\n");
    for (i = 0; i < hisab_jumlah; i++) {
        printf("%lld. %s\n", i + 1, hisab_catatan[i]);
    }
}

static TANDA_TAK_TERPAKAI void galat_runtime(const char *pesan, long long baris)
{
    fprintf(stderr, "Galat baris %lld: %s\n", baris, pesan);
    hisab_cetak();
    exit(1);
}

static TANDA_TAK_TERPAKAI void hisab_catat(const char *catatan)
{
    size_t panjang = strlen(catatan) + 1;
    char *salinan = (char *)malloc(panjang);
    if (salinan == NULL) {
        galat_runtime("memori habis saat mencatat hisab", 0);
    }
    memcpy(salinan, catatan, panjang);
    if (hisab_jumlah == hisab_kapasitas) {
        long long kapasitas_baru =
            hisab_kapasitas == 0 ? 16 : hisab_kapasitas * 2;
        const char **baru = (const char **)realloc(
            hisab_catatan,
            (size_t)kapasitas_baru * sizeof(const char *));
        if (baru == NULL) {
            galat_runtime("memori habis saat mencatat hisab", 0);
        }
        hisab_catatan = baru;
        hisab_kapasitas = kapasitas_baru;
    }
    hisab_catatan[hisab_jumlah++] = salinan;
}

/* --- pecahan eksak --- */
typedef struct {
    long long pembilang;
    long long penyebut;
} Pecahan;

/* Perantara lebar untuk hasil kali silang: __int128 bila tersedia
   (GCC/Clang), supaya luapan 64-bit terdeteksi sebagai galat,
   bukan perilaku tak terdefinisi. Tanpa itu, long long biasa. */
#if defined(__SIZEOF_INT128__)
typedef __int128 Lebar;
typedef unsigned __int128 LebarTakBertanda;
#else
typedef long long Lebar;
typedef unsigned long long LebarTakBertanda;
#endif

static TANDA_TAK_TERPAKAI LebarTakBertanda magnitudo(Lebar x)
{
    return x < 0 ? (LebarTakBertanda)(-(x + 1)) + 1
                 : (LebarTakBertanda)x;
}

static TANDA_TAK_TERPAKAI LebarTakBertanda fpb(LebarTakBertanda a, LebarTakBertanda b)
{
    while (b != 0) {
        LebarTakBertanda r = a % b;
        a = b;
        b = r;
    }
    return a;
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_normalisasi(Lebar p, Lebar q, long long baris)
{
    Pecahan hasil;
    LebarTakBertanda g;
    if (q == 0) {
        galat_runtime("Pembagian dengan nol", baris);
    }
    if (q < 0) {
        p = -p;
        q = -q;
    }
    g = fpb(magnitudo(p), (LebarTakBertanda)q);
    if (g > 1) {
        p /= (Lebar)g;
        q /= (Lebar)g;
    }
    if (p > 9223372036854775807LL || p < -9223372036854775807LL - 1
            || q > 9223372036854775807LL) {
        galat_runtime("Pecahan melampaui jangkauan 64-bit", baris);
    }
    hasil.pembilang = (long long)p;
    hasil.penyebut = (long long)q;
    return hasil;
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_negasi(Pecahan a, long long baris)
{
    Pecahan hasil;
    if (a.pembilang == -9223372036854775807LL - 1) {
        galat_runtime("Pecahan melampaui jangkauan 64-bit", baris);
    }
    hasil.pembilang = -a.pembilang;
    hasil.penyebut = a.penyebut;
    return hasil;
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_tambah(Pecahan a, Pecahan b, long long baris)
{
    LebarTakBertanda g = fpb((LebarTakBertanda)a.penyebut,
                             (LebarTakBertanda)b.penyebut);
    Lebar p = (Lebar)a.pembilang * (b.penyebut / (long long)g)
            + (Lebar)b.pembilang * (a.penyebut / (long long)g);
    Lebar q = (Lebar)(a.penyebut / (long long)g) * b.penyebut;
    return pecahan_normalisasi(p, q, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_kurang(Pecahan a, Pecahan b, long long baris)
{
    return pecahan_tambah(a, pecahan_negasi(b, baris), baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_kali(Pecahan a, Pecahan b, long long baris)
{
    /* Sederhanakan silang dulu agar perantara sekecil mungkin. */
    LebarTakBertanda g1 = fpb(magnitudo(a.pembilang),
                              (LebarTakBertanda)b.penyebut);
    LebarTakBertanda g2 = fpb(magnitudo(b.pembilang),
                              (LebarTakBertanda)a.penyebut);
    Lebar p = (Lebar)(a.pembilang / (long long)g1)
            * (b.pembilang / (long long)g2);
    Lebar q = (Lebar)(a.penyebut / (long long)g2)
            * (b.penyebut / (long long)g1);
    return pecahan_normalisasi(p, q, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_bagi(Pecahan a, Pecahan b, long long baris)
{
    Pecahan kebalikan;
    if (b.pembilang == 0) {
        galat_runtime("Pembagian dengan nol", baris);
    }
    if (b.pembilang > 0) {
        kebalikan.pembilang = b.penyebut;
        kebalikan.penyebut = b.pembilang;
    } else {
        kebalikan.pembilang = -b.penyebut;
        kebalikan.penyebut = -b.pembilang;
    }
    return pecahan_kali(a, kebalikan, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_bagi_bulat(Pecahan a, Pecahan b, long long baris)
{
    /* // ala Python: lantai (floor) dari a/b. */
    Pecahan r = pecahan_bagi(a, b, baris);
    Lebar q;
    if (r.pembilang >= 0) {
        q = r.pembilang / r.penyebut;
    } else {
        q = -((-(Lebar)r.pembilang + r.penyebut - 1) / r.penyebut);
    }
    return pecahan_normalisasi(q, 1, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_sisa(Pecahan a, Pecahan b, long long baris)
{
    /* % ala Python: a - (a // b) * b, tanda mengikuti pembagi. */
    Pecahan q = pecahan_bagi_bulat(a, b, baris);
    return pecahan_kurang(a, pecahan_kali(q, b, baris), baris);
}

static TANDA_TAK_TERPAKAI int pecahan_banding(Pecahan a, Pecahan b)
{
    Lebar kiri = (Lebar)a.pembilang * b.penyebut;
    Lebar kanan = (Lebar)b.pembilang * a.penyebut;
    if (kiri < kanan) {
        return -1;
    }
    if (kiri > kanan) {
        return 1;
    }
    return 0;
}

static TANDA_TAK_TERPAKAI long long pecahan_ke_bulat(Pecahan a)
{
    /* Potong ke arah nol, seperti int() di interpreter. */
    return a.pembilang / a.penyebut;
}

static TANDA_TAK_TERPAKAI void cetak_pecahan(Pecahan a)
{
    if (a.penyebut == 1) {
        printf("%lld", a.pembilang);
    } else {
        printf("%lld/%lld", a.pembilang, a.penyebut);
    }
}

/* --- teks statis: kolam buffer berputar untuk hasil teks()/gabungan.
   Teks literal dan variabel teks literal tidak memakai kolam ini. --- */
#define KOLAM_SLOT 128
#define KOLAM_UKURAN 8192
static TANDA_TAK_TERPAKAI char kolam_teks[KOLAM_SLOT][KOLAM_UKURAN];
static TANDA_TAK_TERPAKAI int kolam_berikut = 0;

static TANDA_TAK_TERPAKAI char *slot_teks(void)
{
    char *s = kolam_teks[kolam_berikut];
    kolam_berikut = (kolam_berikut + 1) % KOLAM_SLOT;
    return s;
}

static TANDA_TAK_TERPAKAI const char *teks_dari_pecahan(Pecahan a)
{
    char *s = slot_teks();
    if (a.penyebut == 1) {
        snprintf(s, KOLAM_UKURAN, "%lld", a.pembilang);
    } else {
        snprintf(s, KOLAM_UKURAN, "%lld/%lld",
                 a.pembilang, a.penyebut);
    }
    return s;
}

static TANDA_TAK_TERPAKAI const char *gabung_teks(const char *a, const char *b,
                               long long baris)
{
    static char sementara[KOLAM_UKURAN];
    char *s = slot_teks();
    /* Slot yang baru diambil bisa saja slot tertua yang masih
       ditunjuk a atau b; selamatkan isinya dulu. */
    if (s == a) {
        strcpy(sementara, a);
        a = sementara;
    } else if (s == b) {
        strcpy(sementara, b);
        b = sementara;
    }
    if (strlen(a) + strlen(b) >= KOLAM_UKURAN) {
        galat_runtime("Teks gabungan melebihi 8191 karakter", baris);
    }
    strcpy(s, a);
    strcat(s, b);
    return s;
}

/* --- kedalaman rekursi ayat (batas sama dengan interpreter) --- */
static TANDA_TAK_TERPAKAI long long kedalaman_ayat = 0;

/* --- wadah: daftar angka, daftar teks, kamus berkunci teks ---
   DaftarAngka/Kamus adalah penunjuk ke header heap: penugasan alias
   berbagi header yang sama, jadi tugas indeks lewat alias terlihat
   di aslinya (seperti interpreter), dan pertumbuhan kamus tidak
   memutus alias. tambah()/gabungan menyalin menjadi wadah baru.
   Penanda beku meniru amanah beku interpreter: wadah beku menolak
   tambah() dan tugas indeks, termasuk lewat alias/parameter.
   DaftarTeks adalah struct nilai {elemen, panjang, beku}; array
   elemennya heap dan dibagi alias dengan cara yang sama. */
typedef struct {
    Pecahan *elemen;
    long long panjang;
    long long kapasitas;
    int beku;
} DaftarAngkaIsi;
typedef DaftarAngkaIsi *DaftarAngka;

typedef struct {
    const char **elemen;
    long long panjang;
    int beku;
} DaftarTeks;

typedef struct {
    const char *kunci;
    Pecahan angka;
    const char *teks;
    int benar;
} EntriKamus;

typedef struct {
    EntriKamus *entri;
    long long panjang;
    long long kapasitas;
    int beku;
    int jenis_nilai; /* 0 belum, 1 angka, 2 teks, 3 benar */
} KamusIsi;
typedef KamusIsi *Kamus;

static TANDA_TAK_TERPAKAI void *alokasi(size_t ukuran, long long baris)
{
    void *p = malloc(ukuran == 0 ? 1 : ukuran);
    if (p == NULL) {
        galat_runtime("memori habis", baris);
    }
    return p;
}

static TANDA_TAK_TERPAKAI const char *salin_teks(const char *s, long long baris)
{
    size_t panjang = strlen(s) + 1;
    char *salinan = (char *)alokasi(panjang, baris);
    memcpy(salinan, s, panjang);
    return salinan;
}

static TANDA_TAK_TERPAKAI long long pecahan_ke_bulat_ketat(Pecahan a,
                                        long long baris)
{
    /* Interpreter hanya menerima bilangan bulat (int/bool) sebagai
       indeks dan jumlah ulangi; pecahan seperti 3/2 ditolak. */
    if (a.penyebut != 1) {
        galat_runtime("'ulangi ... kali' membutuhkan angka", baris);
    }
    return a.pembilang;
}

static TANDA_TAK_TERPAKAI long long indeks_daftar(Pecahan indeks,
                               long long panjang, long long baris,
                               const char *pesan,
                               const char *pesan_bukan_angka)
{
    /* Indeks negatif menghitung dari akhir, seperti interpreter;
       indeks pecahan bukan bulat ditolak seperti interpreter. */
    long long i;
    if (indeks.penyebut != 1) {
        galat_runtime(pesan_bukan_angka, baris);
    }
    i = indeks.pembilang;
    if (i < 0) {
        i += panjang;
    }
    if (i < 0 || i >= panjang) {
        galat_runtime(pesan, baris);
    }
    return i;
}

static TANDA_TAK_TERPAKAI void periksa_beku(int beku, long long baris,
                         const char *pesan)
{
    if (beku) {
        galat_runtime(pesan, baris);
    }
}

/* --- daftar angka --- */
static TANDA_TAK_TERPAKAI DaftarAngka daftar_angka_baru(long long kapasitas,
                                     long long baris)
{
    DaftarAngka d = (DaftarAngka)alokasi(sizeof(DaftarAngkaIsi), baris);
    d->elemen = (Pecahan *)alokasi(
        (size_t)(kapasitas > 0 ? kapasitas : 1) * sizeof(Pecahan), baris);
    d->panjang = 0;
    d->kapasitas = kapasitas;
    d->beku = 0;
    return d;
}

static TANDA_TAK_TERPAKAI DaftarAngka daftar_angka_dari(long long jumlah,
                                     long long baris, ...)
{
    DaftarAngka d = daftar_angka_baru(jumlah, baris);
    va_list ap;
    long long i;
    va_start(ap, baris);
    for (i = 0; i < jumlah; i++) {
        d->elemen[d->panjang++] = va_arg(ap, Pecahan);
    }
    va_end(ap);
    return d;
}

static TANDA_TAK_TERPAKAI DaftarAngka daftar_angka_salin(DaftarAngka d,
                                      long long baris)
{
    DaftarAngka salinan = daftar_angka_baru(d->panjang, baris);
    long long i;
    for (i = 0; i < d->panjang; i++) {
        salinan->elemen[salinan->panjang++] = d->elemen[i];
    }
    return salinan;
}

static TANDA_TAK_TERPAKAI DaftarAngka daftar_angka_tambah(DaftarAngka d,
                                       Pecahan nilai, long long baris)
{
    DaftarAngka hasil;
    periksa_beku(d->beku, baris,
        "Daftar ini adalah amanah (beku); tambah() ditolak agar "
        "alias tidak bisa mengubah titipan");
    hasil = daftar_angka_baru(d->panjang + 1, baris);
    {
        long long i;
        for (i = 0; i < d->panjang; i++) {
            hasil->elemen[hasil->panjang++] = d->elemen[i];
        }
    }
    hasil->elemen[hasil->panjang++] = nilai;
    return hasil;
}

static TANDA_TAK_TERPAKAI DaftarAngka daftar_angka_gabung(DaftarAngka a,
                                       DaftarAngka b, long long baris)
{
    DaftarAngka hasil = daftar_angka_baru(a->panjang + b->panjang, baris);
    long long i;
    for (i = 0; i < a->panjang; i++) {
        hasil->elemen[hasil->panjang++] = a->elemen[i];
    }
    for (i = 0; i < b->panjang; i++) {
        hasil->elemen[hasil->panjang++] = b->elemen[i];
    }
    return hasil;
}

static TANDA_TAK_TERPAKAI Pecahan daftar_angka_ambil(DaftarAngka d,
                                  Pecahan indeks, long long baris)
{
    return d->elemen[indeks_daftar(indeks, d->panjang, baris,
                                   "Indeks di luar jangkauan",
                                   "Indeks harus angka")];
}

static TANDA_TAK_TERPAKAI void daftar_angka_taruh(DaftarAngka d, Pecahan indeks,
                               Pecahan nilai, long long baris)
{
    periksa_beku(d->beku, baris,
        "Isi daftar ini adalah amanah beku dan tidak boleh diubah, "
        "termasuk lewat alias");
    d->elemen[indeks_daftar(indeks, d->panjang, baris,
                            "Indeks di luar jangkauan daftar",
                            "Indeks daftar harus angka")] = nilai;
}

static TANDA_TAK_TERPAKAI DaftarAngka daftar_angka_bekukan(DaftarAngka d,
                                        long long baris)
{
    DaftarAngka salinan = daftar_angka_salin(d, baris);
    salinan->beku = 1;
    return salinan;
}

/* --- daftar teks (elemen selalu salinan milik wadah, agar teks dari
   kolam gabungan tidak berubah saat slotnya ditimpa) --- */
static TANDA_TAK_TERPAKAI DaftarTeks daftar_teks_baru(long long kapasitas,
                                   long long baris)
{
    DaftarTeks d;
    d.elemen = (const char **)alokasi(
        (size_t)(kapasitas > 0 ? kapasitas : 1) * sizeof(const char *),
        baris);
    d.panjang = 0;
    d.beku = 0;
    return d;
}

static TANDA_TAK_TERPAKAI DaftarTeks daftar_teks_dari(long long jumlah,
                                   long long baris, ...)
{
    DaftarTeks d = daftar_teks_baru(jumlah, baris);
    va_list ap;
    long long i;
    va_start(ap, baris);
    for (i = 0; i < jumlah; i++) {
        d.elemen[d.panjang++] = salin_teks(va_arg(ap, const char *),
                                           baris);
    }
    va_end(ap);
    return d;
}

static TANDA_TAK_TERPAKAI DaftarTeks daftar_teks_salin(DaftarTeks d,
                                    long long baris)
{
    DaftarTeks salinan = daftar_teks_baru(d.panjang, baris);
    long long i;
    for (i = 0; i < d.panjang; i++) {
        salinan.elemen[salinan.panjang++] = d.elemen[i];
    }
    return salinan;
}

static TANDA_TAK_TERPAKAI DaftarTeks daftar_teks_tambah(DaftarTeks d,
                                     const char *nilai, long long baris)
{
    DaftarTeks hasil;
    long long i;
    periksa_beku(d.beku, baris,
        "Daftar ini adalah amanah (beku); tambah() ditolak agar "
        "alias tidak bisa mengubah titipan");
    hasil = daftar_teks_baru(d.panjang + 1, baris);
    for (i = 0; i < d.panjang; i++) {
        hasil.elemen[hasil.panjang++] = d.elemen[i];
    }
    hasil.elemen[hasil.panjang++] = salin_teks(nilai, baris);
    return hasil;
}

static TANDA_TAK_TERPAKAI DaftarTeks daftar_teks_gabung(DaftarTeks a,
                                     DaftarTeks b, long long baris)
{
    DaftarTeks hasil = daftar_teks_baru(a.panjang + b.panjang, baris);
    long long i;
    for (i = 0; i < a.panjang; i++) {
        hasil.elemen[hasil.panjang++] = a.elemen[i];
    }
    for (i = 0; i < b.panjang; i++) {
        hasil.elemen[hasil.panjang++] = b.elemen[i];
    }
    return hasil;
}

static TANDA_TAK_TERPAKAI const char *daftar_teks_ambil(DaftarTeks d,
                                     Pecahan indeks, long long baris)
{
    return d.elemen[indeks_daftar(indeks, d.panjang, baris,
                                  "Indeks di luar jangkauan",
                                  "Indeks harus angka")];
}

static TANDA_TAK_TERPAKAI void daftar_teks_taruh(DaftarTeks d, Pecahan indeks,
                              const char *nilai, long long baris)
{
    periksa_beku(d.beku, baris,
        "Isi daftar ini adalah amanah beku dan tidak boleh diubah, "
        "termasuk lewat alias");
    d.elemen[indeks_daftar(indeks, d.panjang, baris,
                           "Indeks di luar jangkauan daftar",
                           "Indeks daftar harus angka")] =
        salin_teks(nilai, baris);
}

static TANDA_TAK_TERPAKAI DaftarTeks daftar_teks_bekukan(DaftarTeks d,
                                      long long baris)
{
    DaftarTeks salinan = daftar_teks_salin(d, baris);
    salinan.beku = 1;
    return salinan;
}

/* --- kamus berkunci teks, nilai homogen --- */
static TANDA_TAK_TERPAKAI Kamus kamus_baru(int jenis_nilai, long long baris)
{
    Kamus k = (Kamus)alokasi(sizeof(KamusIsi), baris);
    k->entri = (EntriKamus *)alokasi(8 * sizeof(EntriKamus), baris);
    k->panjang = 0;
    k->kapasitas = 8;
    k->beku = 0;
    k->jenis_nilai = jenis_nilai;
    return k;
}

static TANDA_TAK_TERPAKAI long long kamus_cari(Kamus k, const char *kunci)
{
    long long i;
    for (i = 0; i < k->panjang; i++) {
        if (strcmp(k->entri[i].kunci, kunci) == 0) {
            return i;
        }
    }
    return -1;
}

static TANDA_TAK_TERPAKAI EntriKamus *kamus_entri_untuk_taruh(
    Kamus k, const char *kunci, int jenis_nilai, long long baris)
{
    long long i;
    periksa_beku(k->beku, baris,
        "Isi kamus ini adalah amanah beku dan tidak boleh diubah, "
        "termasuk lewat alias");
    if (k->jenis_nilai == 0) {
        k->jenis_nilai = jenis_nilai;
    } else if (k->jenis_nilai != jenis_nilai) {
        galat_runtime("Jenis nilai kamus tidak sesuai dengan isi "
                      "kamus ini (kamus subset homogen)", baris);
    }
    i = kamus_cari(k, kunci);
    if (i >= 0) {
        return &k->entri[i];
    }
    if (k->panjang == k->kapasitas) {
        EntriKamus *baru = (EntriKamus *)realloc(
            k->entri, (size_t)(k->kapasitas * 2) * sizeof(EntriKamus));
        if (baru == NULL) {
            galat_runtime("memori habis", baris);
        }
        k->entri = baru;
        k->kapasitas *= 2;
    }
    i = k->panjang++;
    k->entri[i].kunci = salin_teks(kunci, baris);
    k->entri[i].angka.pembilang = 0;
    k->entri[i].angka.penyebut = 1;
    k->entri[i].teks = "";
    k->entri[i].benar = 0;
    return &k->entri[i];
}

static TANDA_TAK_TERPAKAI void kamus_taruh_angka(Kamus k, const char *kunci,
                              Pecahan nilai, long long baris)
{
    kamus_entri_untuk_taruh(k, kunci, 1, baris)->angka = nilai;
}

static TANDA_TAK_TERPAKAI void kamus_taruh_teks(Kamus k, const char *kunci,
                             const char *nilai, long long baris)
{
    kamus_entri_untuk_taruh(k, kunci, 2, baris)->teks =
        salin_teks(nilai, baris);
}

static TANDA_TAK_TERPAKAI void kamus_taruh_benar(Kamus k, const char *kunci,
                              int nilai, long long baris)
{
    kamus_entri_untuk_taruh(k, kunci, 3, baris)->benar = nilai;
}

static TANDA_TAK_TERPAKAI Kamus kamus_dari_angka(long long jumlah,
                              long long baris, ...)
{
    Kamus k = kamus_baru(1, baris);
    va_list ap;
    long long i;
    va_start(ap, baris);
    for (i = 0; i < jumlah; i++) {
        const char *kunci = va_arg(ap, const char *);
        Pecahan nilai = va_arg(ap, Pecahan);
        kamus_taruh_angka(k, kunci, nilai, baris);
    }
    va_end(ap);
    return k;
}

static TANDA_TAK_TERPAKAI Kamus kamus_dari_teks(long long jumlah,
                             long long baris, ...)
{
    Kamus k = kamus_baru(2, baris);
    va_list ap;
    long long i;
    va_start(ap, baris);
    for (i = 0; i < jumlah; i++) {
        const char *kunci = va_arg(ap, const char *);
        const char *nilai = va_arg(ap, const char *);
        kamus_taruh_teks(k, kunci, nilai, baris);
    }
    va_end(ap);
    return k;
}

static TANDA_TAK_TERPAKAI Kamus kamus_dari_benar(long long jumlah,
                              long long baris, ...)
{
    Kamus k = kamus_baru(3, baris);
    va_list ap;
    long long i;
    va_start(ap, baris);
    for (i = 0; i < jumlah; i++) {
        const char *kunci = va_arg(ap, const char *);
        int nilai = va_arg(ap, int);
        kamus_taruh_benar(k, kunci, nilai, baris);
    }
    va_end(ap);
    return k;
}

static TANDA_TAK_TERPAKAI void galat_kunci(const char *kunci, long long baris)
{
    fprintf(stderr, "Galat baris %lld: Kunci '%s' tidak ada di "
                    "kamus ini\n", baris, kunci);
    hisab_cetak();
    exit(1);
}

static TANDA_TAK_TERPAKAI EntriKamus *kamus_entri_untuk_ambil(
    Kamus k, const char *kunci, int jenis_nilai, long long baris)
{
    long long i;
    if (k->jenis_nilai != 0 && k->jenis_nilai != jenis_nilai) {
        galat_runtime("Jenis nilai kamus tidak sesuai dengan isi "
                      "kamus ini (kamus subset homogen)", baris);
    }
    i = kamus_cari(k, kunci);
    if (i < 0) {
        galat_kunci(kunci, baris);
    }
    return &k->entri[i];
}

static TANDA_TAK_TERPAKAI Pecahan kamus_ambil_angka(Kamus k,
                                 const char *kunci, long long baris)
{
    return kamus_entri_untuk_ambil(k, kunci, 1, baris)->angka;
}

static TANDA_TAK_TERPAKAI const char *kamus_ambil_teks(Kamus k,
                                    const char *kunci, long long baris)
{
    return kamus_entri_untuk_ambil(k, kunci, 2, baris)->teks;
}

static TANDA_TAK_TERPAKAI int kamus_ambil_benar(Kamus k, const char *kunci,
                             long long baris)
{
    return kamus_entri_untuk_ambil(k, kunci, 3, baris)->benar;
}

static TANDA_TAK_TERPAKAI Kamus kamus_bekukan(Kamus k, long long baris)
{
    Kamus salinan = kamus_baru(k->jenis_nilai, baris);
    long long i;
    for (i = 0; i < k->panjang; i++) {
        if (k->jenis_nilai == 1) {
            kamus_taruh_angka(salinan, k->entri[i].kunci,
                              k->entri[i].angka, baris);
        } else if (k->jenis_nilai == 2) {
            kamus_taruh_teks(salinan, k->entri[i].kunci,
                             k->entri[i].teks, baris);
        } else if (k->jenis_nilai == 3) {
            kamus_taruh_benar(salinan, k->entri[i].kunci,
                              k->entri[i].benar, baris);
        }
    }
    salinan->beku = 1;
    return salinan;
}

/* --- panjang teks (titik kode UTF-8, seperti len() interpreter) --- */
static TANDA_TAK_TERPAKAI long long panjang_teks(const char *s)
{
    long long n = 0;
    const unsigned char *p = (const unsigned char *)s;
    while (*p != '\0') {
        if ((*p & 0xC0) != 0x80) {
            n++;
        }
        p++;
    }
    return n;
}

/* --- format teks daftar/kamus, sama dengan format_nilai interpreter:
   [1, 1/2], [Aisyah, Maryam], {'nama': Fatimah, 'umur': 10} --- */
static TANDA_TAK_TERPAKAI void sambung_teks(char *slot, long long *posisi,
                         const char *potongan, long long baris)
{
    long long panjang = (long long)strlen(potongan);
    if (*posisi + panjang >= KOLAM_UKURAN) {
        galat_runtime("Teks daftar/kamus melebihi 8191 karakter", baris);
    }
    memcpy(slot + *posisi, potongan, (size_t)panjang + 1);
    *posisi += panjang;
}

static TANDA_TAK_TERPAKAI void sambung_pecahan(char *slot, long long *posisi,
                            Pecahan a, long long baris)
{
    char sementara[64];
    if (a.penyebut == 1) {
        snprintf(sementara, sizeof(sementara), "%lld", a.pembilang);
    } else {
        snprintf(sementara, sizeof(sementara), "%lld/%lld",
                 a.pembilang, a.penyebut);
    }
    sambung_teks(slot, posisi, sementara, baris);
}

static TANDA_TAK_TERPAKAI const char *teks_dari_daftar_angka(DaftarAngka d,
                                           long long baris)
{
    char *s = slot_teks();
    long long posisi = 0;
    long long i;
    s[0] = '\0';
    sambung_teks(s, &posisi, "[", baris);
    for (i = 0; i < d->panjang; i++) {
        if (i > 0) {
            sambung_teks(s, &posisi, ", ", baris);
        }
        sambung_pecahan(s, &posisi, d->elemen[i], baris);
    }
    sambung_teks(s, &posisi, "]", baris);
    return s;
}

static TANDA_TAK_TERPAKAI const char *teks_dari_daftar_teks(DaftarTeks d,
                                          long long baris)
{
    char *s = slot_teks();
    long long posisi = 0;
    long long i;
    s[0] = '\0';
    sambung_teks(s, &posisi, "[", baris);
    for (i = 0; i < d.panjang; i++) {
        if (i > 0) {
            sambung_teks(s, &posisi, ", ", baris);
        }
        sambung_teks(s, &posisi, d.elemen[i], baris);
    }
    sambung_teks(s, &posisi, "]", baris);
    return s;
}

static TANDA_TAK_TERPAKAI void sambung_kunci_kamus(char *slot,
                                long long *posisi, const char *kunci,
                                long long baris)
{
    /* Meniru repr() Python untuk kunci teks yang lazim. */
    const unsigned char *p = (const unsigned char *)kunci;
    sambung_teks(slot, posisi, "'", baris);
    while (*p != '\0') {
        char potongan[8];
        if (*p == '\\' || *p == '\'') {
            potongan[0] = '\\';
            potongan[1] = (char)*p;
            potongan[2] = '\0';
        } else if (*p == '\n') {
            strcpy(potongan, "\\n");
        } else if (*p == '\r') {
            strcpy(potongan, "\\r");
        } else if (*p == '\t') {
            strcpy(potongan, "\\t");
        } else if (*p < 0x20 || *p == 0x7F) {
            snprintf(potongan, sizeof(potongan), "\\x%02x", *p);
        } else {
            potongan[0] = (char)*p;
            potongan[1] = '\0';
        }
        sambung_teks(slot, posisi, potongan, baris);
        p++;
    }
    sambung_teks(slot, posisi, "'", baris);
}

static TANDA_TAK_TERPAKAI const char *teks_dari_kamus(Kamus k, long long baris)
{
    char *s = slot_teks();
    long long posisi = 0;
    long long i;
    s[0] = '\0';
    sambung_teks(s, &posisi, "{", baris);
    for (i = 0; i < k->panjang; i++) {
        if (i > 0) {
            sambung_teks(s, &posisi, ", ", baris);
        }
        sambung_kunci_kamus(s, &posisi, k->entri[i].kunci, baris);
        sambung_teks(s, &posisi, ": ", baris);
        if (k->jenis_nilai == 1) {
            sambung_pecahan(s, &posisi, k->entri[i].angka, baris);
        } else if (k->jenis_nilai == 2) {
            sambung_teks(s, &posisi, k->entri[i].teks, baris);
        } else if (k->jenis_nilai == 3) {
            sambung_teks(s, &posisi,
                         k->entri[i].benar ? "benar" : "salah", baris);
        }
    }
    sambung_teks(s, &posisi, "}", baris);
    return s;
}
"""


def kompilasi(sumber, nama_sumber, cetak_niat=False):
    """Sumber .ones -> sumber C99 (str). GalatTheOnes dari parser dan
    GalatKompilasi dari pemeriksaan subset diteruskan ke pemanggil."""
    program = theones.Parser(theones.lex(sumber)).parse_program()
    pembangkit = PembangkitC(program[1], cetak_niat=cetak_niat)
    return pembangkit.bangkitkan(program, nama_sumber)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="kompilasi.py",
        description="Kompilasi subset THE ONES (.ones) ke C99, "
                    "opsional langsung dibangun jadi biner native.")
    parser.add_argument("masukan", help="berkas .ones yang dikompilasi")
    parser.add_argument("-o", "--keluaran", metavar="BERKAS.c",
                        help="tulis sumber C ke berkas ini "
                             "(bawaan: stdout, atau <bangun>.c bila "
                             "--bangun dipakai)")
    parser.add_argument("--bangun", metavar="BINAER",
                        help="juga bangun biner native dengan "
                             "cc -std=c99 -O2 -Wall")
    parser.add_argument("--cetak-niat", action="store_true",
                        help="biner mencetak baris 'Niat: ...' lebih "
                             "dulu (bawaan: niat hanya komentar di C, "
                             "seperti interpreter yang tidak "
                             "mencetaknya)")
    args = parser.parse_args(argv)

    jalur_masukan = Path(args.masukan)
    try:
        sumber = jalur_masukan.read_text(encoding="utf-8")
    except OSError as galat:
        print(f"Galat: tidak bisa membaca {args.masukan}: "
              f"{galat.strerror}", file=sys.stderr)
        return 1

    try:
        kode_c = kompilasi(sumber, jalur_masukan.name,
                           cetak_niat=args.cetak_niat)
    except (theones.GalatTheOnes, GalatKompilasi) as galat:
        print(f"Galat kompilasi: {galat}", file=sys.stderr)
        return 1

    jalur_c = args.keluaran
    if jalur_c is None and args.bangun:
        jalur_c = args.bangun + ".c"
    if jalur_c is None:
        sys.stdout.write(kode_c)
        return 0
    try:
        Path(jalur_c).write_text(kode_c, encoding="utf-8")
    except OSError as galat:
        print(f"Galat: tidak bisa menulis {jalur_c}: "
              f"{galat.strerror}", file=sys.stderr)
        return 1

    if args.bangun:
        perintah = ["cc", "-std=c99", "-O2", "-Wall",
                    "-o", args.bangun, jalur_c]
        try:
            hasil = subprocess.run(perintah, capture_output=True,
                                   text=True)
        except OSError as galat:
            print(f"Galat: tidak bisa menjalankan cc: {galat}",
                  file=sys.stderr)
            return 1
        if hasil.returncode != 0:
            sys.stderr.write(hasil.stderr)
            print(f"Galat: cc gagal membangun {args.bangun}",
                  file=sys.stderr)
            return 1
        if hasil.stderr:
            sys.stderr.write(hasil.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
