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
sini hanyalah pemeriksaan subset + pembangkit kode C. Konstruk di
luar subset adalah galat kompilasi yang menyebut konstruk dan
barisnya — tidak pernah diterjemahkan diam-diam menjadi kode yang
salah.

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


# Jenis nilai dalam subset.
ANGKA = "angka"          # Pecahan eksak (struct Pecahan di C)
TEKS = "teks"            # const char *
BENAR = "benar"          # int 0/1
DAFTAR_TEKS = "daftar teks"  # array statis const char * + panjang

BATAS_LLONG = 2 ** 63 - 1


def literal_c(teks, baris):
    """Teks Python -> literal string C yang aman (UTF-8 apa adanya,
    karakter kontrol di-escape oktal tiga digit agar tidak ambigu)."""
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
        elif 0x20 <= byte < 0x7F or byte >= 0x80:
            bagian.append(chr(byte))
        else:
            bagian.append(f"\\{byte:03o}")
    bagian.append('"')
    return "".join(bagian)


class Variabel:
    __slots__ = ("jenis", "amanah", "pasti")

    def __init__(self, jenis, amanah, pasti):
        self.jenis = jenis
        self.amanah = amanah
        # pasti = terbukti sudah terisi di semua jalur menuju titik
        # ini (analisis definite-assignment sederhana).
        self.pasti = pasti

    def salin(self):
        return Variabel(self.jenis, self.amanah, self.pasti)


class PembangkitC:
    """Satu lintasan: periksa subset + jenis, kumpulkan baris badan
    main(), deklarasi variabel, dan array daftar statis."""

    def __init__(self, niat, cetak_niat=False):
        self.niat = niat
        self.cetak_niat = cetak_niat
        self.lingkungan = {}        # nama -> Variabel
        self.daftar_statis = []     # baris C tingkat berkas
        self.badan = []             # baris C di dalam main()
        self.penghitung_sementara = 0
        self.kedalaman_ulangi = 0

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
                f"Nama '{nama}' tidak bisa menjadi nama variabel C "
                "(subset ke-C hanya menerima nama ASCII)", baris)
        return "v_" + nama

    def sementara(self, awalan):
        self.penghitung_sementara += 1
        return f"__{awalan}{self.penghitung_sementara}"

    def tulis(self, baris_c, indentasi):
        self.badan.append("    " * indentasi + baris_c)

    # -- program --------------------------------------------------------
    def bangkitkan(self, program, nama_sumber):
        _, niat, surah_list = program
        if len(surah_list) != 1:
            _, baris, nama, _ = surah_list[1]
            self.tolak(f"surah kedua ('{nama}')", baris,
                       "subset hanya satu surah")
        _, _, nama_surah, isi = surah_list[0]
        utama = None
        for pernyataan in isi:
            if pernyataan[0] == "kelas":
                self.tolak(f"kelas '{pernyataan[2]}'", pernyataan[1])
            if pernyataan[0] != "ayat":
                self.tolak(
                    f"pernyataan tingkat surah '{pernyataan[0]}'",
                    pernyataan[1],
                    "subset hanya 'ayat utama' di dalam surah")
            _, baris, nama_ayat, parameter, badan = pernyataan
            if nama_ayat != "utama":
                self.tolak(f"ayat '{nama_ayat}'", baris,
                           "subset hanya ayat utama, tanpa ayat "
                           "pembantu/closure")
            if parameter:
                self.tolak("ayat utama berparameter", baris,
                           "ayat utama subset tidak menerima parameter")
            if utama is not None:
                self.tolak("ayat utama kedua", baris)
            utama = badan
        if utama is None:
            raise GalatKompilasi(
                f"Surah '{nama_surah}' tidak memiliki ayat utama")

        if self.cetak_niat:
            self.tulis(f"printf(\"%s\\n\", {literal_c('Niat: ' + niat, 1)});", 1)
        self.pernyataan_blok(utama, 1)
        self.tulis("hisab_cetak();", 1)
        self.tulis("return 0;", 1)
        return self.rakit(nama_sumber, nama_surah)

    def rakit(self, nama_sumber, nama_surah):
        niat_aman = self.niat.replace("*/", "* /").replace("\n", " ")
        deklarasi = []
        for nama, var in self.lingkungan.items():
            c = self.nama_c(nama, None)
            if var.jenis == ANGKA:
                deklarasi.append(f"    Pecahan {c} = {{0, 1}};")
            elif var.jenis == TEKS:
                deklarasi.append(f"    const char *{c} = \"\";")
            elif var.jenis == BENAR:
                deklarasi.append(f"    int {c} = 0;")
            # daftar teks: array statis tingkat berkas, tanpa deklarasi
            # lokal (lihat daftar_statis).
        bagian = [
            "/* Dihasilkan oleh sistem/ke-c/kompilasi.py dari "
            f"{nama_sumber} — jangan diedit langsung. */",
            "/* bismillah */",
            f"/* niat: {niat_aman} */",
            f"/* surah {nama_surah}, ayat utama -> main() */",
            "",
            RUNTIME_C.rstrip("\n"),
            "",
        ]
        if self.daftar_statis:
            bagian.extend(self.daftar_statis)
            bagian.append("")
        bagian.append("int main(void)")
        bagian.append("{")
        bagian.extend(deklarasi)
        bagian.extend(self.badan)
        bagian.append("}")
        bagian.append("")
        return "\n".join(bagian)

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
                    raise GalatKompilasi(
                        f"Variabel '{nama}' berjenis {acuan.jenis} di "
                        f"satu cabang dan {var.jenis} di cabang lain; "
                        "subset ke-C menuntut satu jenis tetap")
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
            hasil[nama] = Variabel(acuan.jenis, acuan.amanah, pasti)
        self.lingkungan = hasil

    def gabung_ulangi(self, lingkungan_badan):
        """Sesudah ulangi: deklarasi baru di badan terdaftar, tetapi
        'pasti' tidak bertambah (badan bisa jalan nol kali)."""
        for nama, var in lingkungan_badan.items():
            if nama not in self.lingkungan:
                self.lingkungan[nama] = Variabel(
                    var.jenis, var.amanah, False)
            elif self.lingkungan[nama].jenis != var.jenis:
                raise GalatKompilasi(
                    f"Variabel '{nama}' berubah jenis di dalam ulangi")

    # -- pernyataan ---------------------------------------------------------
    def pernyataan_blok(self, blok, indentasi):
        for pernyataan in blok:
            self.pernyataan(pernyataan, indentasi)

    def pernyataan(self, node, indentasi):
        jenis = node[0]
        baris = node[1]
        if jenis in ("amanah", "tugas"):
            self.pernyataan_tugas(node, indentasi)
        elif jenis == "jika":
            self.pernyataan_jika(node, indentasi)
        elif jenis == "ulangi_kali":
            _, _, jumlah, badan = node
            kode_jumlah = self.ekspresi_jenis(jumlah, ANGKA,
                                              "'ulangi ... kali'")
            batas = self.sementara("batas")
            indeks = self.sementara("i")
            self.tulis("{", indentasi)
            self.tulis(
                f"long long {batas} = pecahan_ke_bulat({kode_jumlah});",
                indentasi + 1)
            self.tulis(
                f"for (long long {indeks} = 0; {indeks} < {batas}; "
                f"{indeks}++) {{", indentasi + 1)
            self.badan_ulangi(badan, indentasi + 2)
            self.tulis("}", indentasi + 1)
            self.tulis("}", indentasi)
        elif jenis == "ulangi_selama":
            _, _, kondisi, badan = node
            kode_kondisi = self.kondisi(kondisi)
            self.tulis(f"while ({kode_kondisi}) {{", indentasi)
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
        elif jenis == "expr":
            self.pernyataan_ekspresi(node[2], indentasi)
        elif jenis == "ayat":
            self.tolak(f"ayat bersarang '{node[2]}'", baris,
                       "tanpa closure di subset ke-C")
        elif jenis == "kelas":
            self.tolak(f"kelas '{node[2]}'", baris)
        elif jenis == "impor":
            self.tolak(f"impor \"{node[2]}\"", baris)
        elif jenis == "kembali":
            self.tolak("kembali", baris,
                       "ayat utama subset berjalan sampai selesai")
        elif jenis == "tawakkal":
            self.tolak("tawakkal/jika_gagal", baris)
        elif jenis == "tugas_indeks":
            self.tolak(f"penugasan indeks {node[2]}[...]", baris)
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
        ada = self.lingkungan.get(nama)
        if ada is not None and ada.amanah:
            raise GalatKompilasi(
                f"'{nama}' adalah amanah dan tidak boleh diubah", baris)
        if amanah_baru and ada is not None:
            raise GalatKompilasi(
                f"'{nama}' sudah dideklarasikan", baris)

        if expr[0] == "daftar":
            self.tugas_daftar(nama, expr, amanah_baru, baris, indentasi)
            return

        jenis_expr, kode = self.ekspresi(expr)
        if jenis_expr == DAFTAR_TEKS:
            self.tolak("daftar teks bukan literal", baris,
                       "daftar hanya boleh literal [...] langsung")
        if ada is not None and ada.jenis != jenis_expr:
            raise GalatKompilasi(
                f"Variabel '{nama}' berjenis {ada.jenis}, tidak bisa "
                f"diisi {jenis_expr} (subset ke-C: satu variabel satu "
                "jenis tetap)", baris)
        self.lingkungan[nama] = Variabel(
            jenis_expr, amanah_baru or (ada.amanah if ada else False),
            True)
        self.tulis(f"{self.nama_c(nama, baris)} = {kode};", indentasi)

    def tugas_daftar(self, nama, expr, amanah_baru, baris, indentasi):
        _, baris_daftar, elemen = expr
        if nama in self.lingkungan:
            raise GalatKompilasi(
                f"Daftar '{nama}' sudah dideklarasikan; daftar subset "
                "ke-C statis dan tidak bisa ditugaskan ulang", baris)
        literal = []
        for e in elemen:
            if e[0] != "teks":
                self.tolak("elemen daftar bukan teks literal", e[1],
                           "daftar subset hanya berisi teks literal")
            literal.append(literal_c(e[2], e[1]))
        c = self.nama_c(nama, baris)
        isi = ", ".join(literal) if literal else '""'
        self.daftar_statis.append(
            f"static TANDA_TAK_TERPAKAI const char *{c}[] = {{ {isi} }};")
        self.daftar_statis.append(
            f"static TANDA_TAK_TERPAKAI const long long {c}__panjang = {len(literal)}LL;")
        self.lingkungan[nama] = Variabel(DAFTAR_TEKS, amanah_baru, True)
        self.tulis(
            f"/* {nama} = daftar teks statis ({len(literal)} elemen) */",
            indentasi)

    def pernyataan_jika(self, node, indentasi):
        _, _baris, cabang, selain = node
        lingkungan_cabang = []
        for i, (kondisi, badan) in enumerate(cabang):
            kode_kondisi = self.kondisi(kondisi)
            awalan = "if" if i == 0 else "} else if"
            self.tulis(f"{awalan} ({kode_kondisi}) {{", indentasi)
            lingkungan_sebelum = self.lingkungan
            self.lingkungan = self.salin_lingkungan()
            self.pernyataan_blok(badan, indentasi + 1)
            lingkungan_cabang.append(self.lingkungan)
            self.lingkungan = lingkungan_sebelum
        if selain is not None:
            self.tulis("} else {", indentasi)
            lingkungan_sebelum = self.lingkungan
            self.lingkungan = self.salin_lingkungan()
            self.pernyataan_blok(selain, indentasi + 1)
            lingkungan_cabang.append(self.lingkungan)
            self.lingkungan = lingkungan_sebelum
        self.tulis("}", indentasi)
        self.gabung_cabang(lingkungan_cabang, selain is not None)

    def pernyataan_ulangi_dalam(self, node, indentasi):
        _, baris, nama, daftar_expr, badan = node
        if daftar_expr[0] == "nama":
            nama_daftar = daftar_expr[2]
            var_daftar = self.lingkungan.get(nama_daftar)
            if var_daftar is None or not var_daftar.pasti:
                raise GalatKompilasi(
                    f"Daftar '{nama_daftar}' belum dideklarasikan",
                    daftar_expr[1])
            if var_daftar.jenis != DAFTAR_TEKS:
                self.tolak(
                    f"ulangi {nama} dalam {nama_daftar} "
                    f"({var_daftar.jenis})", baris,
                    "subset hanya mengulang daftar teks")
            array_c = self.nama_c(nama_daftar, baris)
            panjang_c = array_c + "__panjang"
        elif daftar_expr[0] == "daftar":
            # Literal langsung: jadikan array statis sementara.
            sementara_nama = self.sementara("daftar")
            literal = []
            for e in daftar_expr[2]:
                if e[0] != "teks":
                    self.tolak("elemen daftar bukan teks literal", e[1])
                literal.append(literal_c(e[2], e[1]))
            isi = ", ".join(literal) if literal else '""'
            self.daftar_statis.append(
                f"static TANDA_TAK_TERPAKAI const char *{sementara_nama}[] = {{ {isi} }};")
            array_c = sementara_nama
            panjang_c = f"{len(literal)}LL"
        else:
            self.tolak("ulangi ... dalam <ekspresi>", baris,
                       "subset hanya nama daftar teks atau literalnya")

        ada = self.lingkungan.get(nama)
        if ada is not None and ada.amanah:
            raise GalatKompilasi(
                f"Variabel ulangi '{nama}' adalah amanah dan tidak "
                "boleh diubah", baris)
        if ada is not None and ada.jenis != TEKS:
            raise GalatKompilasi(
                f"Variabel ulangi '{nama}' berjenis {ada.jenis}, "
                "elemen daftar teks berjenis teks", baris)

        indeks = self.sementara("i")
        self.tulis("{", indentasi)
        self.tulis(
            f"for (long long {indeks} = 0; {indeks} < {panjang_c}; "
            f"{indeks}++) {{", indentasi + 1)
        self.tulis(
            f"{self.nama_c(nama, baris)} = {array_c}[{indeks}];",
            indentasi + 2)

        lingkungan_sebelum = self.lingkungan
        self.lingkungan = self.salin_lingkungan()
        self.lingkungan[nama] = Variabel(TEKS, False, True)
        self.kedalaman_ulangi += 1
        try:
            self.pernyataan_blok(badan, indentasi + 2)
        finally:
            self.kedalaman_ulangi -= 1
        lingkungan_badan = self.lingkungan
        self.lingkungan = lingkungan_sebelum
        self.gabung_ulangi(lingkungan_badan)
        # Variabel ulangi tetap terdaftar (di interpreter ia bertahan
        # sesudah ulangi), tetapi tidak 'pasti' (daftar bisa kosong).
        if nama not in self.lingkungan:
            self.lingkungan[nama] = Variabel(TEKS, False, False)

        self.tulis("}", indentasi + 1)
        self.tulis("}", indentasi)

    def pernyataan_ekspresi(self, expr, indentasi):
        baris = expr[1]
        if expr[0] != "panggil":
            self.tolak("pernyataan ekspresi bukan pemanggilan", baris,
                       "subset hanya ucap(...)/hisab.catat(...)")
        fungsi, argumen = expr[2], expr[3]
        if fungsi[0] == "nama" and fungsi[2] == "ucap":
            self.ucap(argumen, baris, indentasi)
            return
        if (fungsi[0] == "atribut" and fungsi[2][0] == "nama"
                and fungsi[2][2] == "hisab" and fungsi[3] == "catat"):
            if len(argumen) != 1:
                raise GalatKompilasi(
                    "hisab.catat() membutuhkan tepat 1 argumen teks",
                    baris)
            kode = self.ekspresi_jenis(argumen[0], TEKS, "hisab.catat()")
            self.tulis(f"hisab_catat({kode});", indentasi)
            return
        self.tolak(f"pemanggilan {self.nama_panggilan(fungsi)}",
                   baris, "subset hanya ucap() dan hisab.catat() "
                          "sebagai pernyataan")

    def nama_panggilan(self, fungsi):
        if fungsi[0] == "nama":
            return f"{fungsi[2]}()"
        if fungsi[0] == "atribut" and fungsi[2][0] == "nama":
            return f"{fungsi[2][2]}.{fungsi[3]}()"
        return "ekspresi"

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
            elif jenis == TEKS:
                self.tulis(f"fputs({kode}, stdout);", indentasi)
            elif jenis == BENAR:
                self.tulis(
                    f"fputs({kode} ? \"benar\" : \"salah\", stdout);",
                    indentasi)
            else:
                self.tolak(f"ucap({jenis})", arg[1])
        self.tulis("putchar('\\n');", indentasi)

    # -- ekspresi ---------------------------------------------------------
    def kondisi(self, expr):
        """Ekspresi apa pun -> kode C int (kebenaran ala interpreter:
        angka != 0, teks tidak kosong, benar apa adanya)."""
        jenis, kode = self.ekspresi(expr)
        if jenis == ANGKA:
            return f"({kode}.pembilang != 0)"
        if jenis == TEKS:
            return f"({kode}[0] != '\\0')"
        if jenis == BENAR:
            return f"({kode})"
        self.tolak(f"kondisi berjenis {jenis}", expr[1])

    def ekspresi_jenis(self, expr, jenis_diminta, konteks):
        jenis, kode = self.ekspresi(expr)
        if jenis != jenis_diminta:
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
        self.tolak(f"mengubah {jenis} menjadi teks", baris)

    def ekspresi(self, expr):
        """-> (jenis, kode C)."""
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
            var = self.lingkungan.get(nama)
            if var is None:
                raise GalatKompilasi(
                    f"Variabel '{nama}' belum dideklarasikan", baris)
            if not var.pasti:
                raise GalatKompilasi(
                    f"Variabel '{nama}' belum tentu terisi di titik "
                    "ini (mungkin hanya diisi di cabang/ulangi yang "
                    "tidak jalan)", baris)
            if var.jenis == DAFTAR_TEKS:
                self.tolak(f"memakai daftar '{nama}' sebagai nilai",
                           baris, "daftar subset hanya untuk "
                                  "ulangi ... dalam")
            return var.jenis, self.nama_c(nama, baris)
        if jenis_node == "daftar":
            self.tolak("daftar teks di tengah ekspresi", baris,
                       "daftar hanya boleh ditugaskan atau diulang "
                       "langsung")
        if jenis_node == "kamus":
            self.tolak("kamus {...}", baris)
        if jenis_node == "indeks":
            self.tolak("pengindeksan [...]", baris)
        if jenis_node == "atribut":
            self.tolak(
                f"atribut .{expr[3]}", baris,
                "satu-satunya atribut subset adalah hisab.catat()")
        if jenis_node == "negatif":
            kode = self.ekspresi_jenis(expr[2], ANGKA, "tanda '-'")
            return ANGKA, f"pecahan_negasi({kode}, {baris}LL)"
        if jenis_node == "tidak":
            return BENAR, f"(!{self.kondisi(expr[2])})"
        if jenis_node in ("dan", "atau"):
            kiri = self.kondisi(expr[2])
            kanan = self.kondisi(expr[3])
            op = "&&" if jenis_node == "dan" else "||"
            return BENAR, f"({kiri} {op} {kanan})"
        if jenis_node == "hitung":
            return self.hitung(expr)
        if jenis_node == "banding":
            return self.banding(expr)
        if jenis_node == "panggil":
            return self.panggil(expr)
        self.tolak(f"ekspresi '{jenis_node}'", baris)

    def ke_angka(self, jenis, kode):
        # Di interpreter benar/salah adalah bool Python (subkelas
        # int), jadi benar + 1 == 2 dan benar == 1. Samakan di sini.
        if jenis == BENAR:
            return f"((Pecahan){{{kode}, 1LL}})"
        return kode

    def hitung(self, expr):
        _, baris, op, kiri_node, kanan_node = expr
        jenis_kiri, kode_kiri = self.ekspresi(kiri_node)
        jenis_kanan, kode_kanan = self.ekspresi(kanan_node)
        if op == "+" and TEKS in (jenis_kiri, jenis_kanan):
            # Seperti interpreter: '+' dengan teks menggabungkan
            # format teks kedua sisi.
            a = self.ke_teks(jenis_kiri, kode_kiri, baris)
            b = self.ke_teks(jenis_kanan, kode_kanan, baris)
            return TEKS, f"gabung_teks({a}, {b}, {baris}LL)"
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
        jenis_kanan, kode_kanan = self.ekspresi(kanan_node)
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

    def panggil(self, expr):
        _, baris, fungsi, argumen = expr
        if fungsi[0] == "nama" and fungsi[2] == "teks":
            if len(argumen) != 1:
                raise GalatKompilasi(
                    "teks() membutuhkan tepat 1 argumen", baris)
            jenis, kode = self.ekspresi(argumen[0])
            return TEKS, self.ke_teks(jenis, kode, baris)
        if fungsi[0] == "nama" and fungsi[2] == "tabayyun":
            return BENAR, self.tabayyun(argumen, baris)
        if fungsi[0] == "nama" and fungsi[2] == "ucap":
            self.tolak("ucap() sebagai nilai", baris,
                       "ucap hanya sebagai pernyataan")
        self.tolak(f"pemanggilan {self.nama_panggilan(fungsi)}", baris,
                   "fungsi subset hanya teks() dan tabayyun() sebagai "
                   "nilai")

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
# sama seperti Fraction di interpreter: 1/8 tetap 1/8.
RUNTIME_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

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
