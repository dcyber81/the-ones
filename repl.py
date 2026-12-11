#!/usr/bin/env python3
"""REPL THE ONES — sesi interaktif untuk mencoba bahasa ini baris demi baris.

Penggunaan:
    python3 repl.py [--niat "tujuan sesi"] [-- argumen...]

Seperti program .ones, sesi dibuka dengan niat: berikan lewat --niat,
atau jawab prompt-nya di terminal. Bila masukan bukan terminal (mis.
di-pipe) dan --niat tidak diberikan, niat bawaan dipakai supaya sesi
tetap bisa berjalan tanpa prompt.

Di dalam sesi:
  - ekspresi (mis. 1/8 + 1/8) dicetak nilainya;
  - pernyataan (amanah, penugasan, ucap(...), hisab.catat(...), ...)
    langsung dijalankan; variabel, amanah, dan ayat yang dibuat tetap
    hidup selama sesi;
  - blok multi-baris (jika/ulangi/untuk setiap/ayat/tawakkal/surah yang
    diakhiri ':') dilanjutkan dengan prompt '...' sampai baris kosong;
  - perintah sesi: :bantuan, :hisab, :keluar;
  - galat ditampilkan, sesi tidak ikut mati;
  - saat keluar (EOF/Ctrl-D atau :keluar) catatan hisab dicetak.

Catatan: ayat bernama 'utama' yang didefinisikan di REPL tidak
dipanggil otomatis (itu titik masuk program berkas); panggil sendiri
dengan utama(). Argumen sesudah '--' tersedia lewat argumen() dan
berstatus haram, sama seperti di program berkas.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theones import (  # noqa: E402
    VERSI, GalatTheOnes, Interpreter, Parser, format_nilai, lex,
)

NIAT_BAWAAN = "belajar dan mencoba THE ONES di REPL"
# Kata awal baris yang membuka blok multi-baris.
PEMBUKA_BLOK = ("jika", "selain", "ulangi", "untuk", "ayat",
                "tawakkal", "jika_gagal", "surah")

BANTUAN = """\
Perintah sesi:
  :bantuan   tampilkan bantuan ini
  :hisab     tampilkan catatan hisab sejauh ini
  :keluar    akhiri sesi (hisab dicetak)

Contoh:
  amanah nama = "Miftah"
  ucap("Assalamualaikum, " + nama)
  1/8 + 1/8
  jika tabayyun(nama) maka:
      ucap("nama terverifikasi")
  <baris kosong untuk menjalankan blok>
  ayat sapa(siapa):
      kembali "Assalamualaikum, " + siapa
  <baris kosong>
  sapa(nama)
  hisab.catat("sesi belajar berjalan")"""


class SesiRepl:
    """Satu sesi REPL: satu Interpreter yang hidup selama sesi, sehingga
    variabel/amanah/ayat/hisab persisten antarbaris."""

    def __init__(self, niat, argumen=None, direktori="."):
        self.niat = niat
        self.interp = Interpreter(direktori=direktori, argumen=argumen)
        self.interp.niat = niat

    # -- menjalankan potongan masukan ------------------------------------
    def jalankan_potongan(self, baris_list):
        """Jalankan satu potongan (satu baris atau satu blok).
        Mengembalikan teks hasil ekspresi untuk dicetak, atau None."""
        teks = "\n".join(baris_list)
        if not teks.strip():
            return None
        pertama = baris_list[0].strip()
        if pertama == "bismillah" and len(baris_list) == 1:
            return None  # sesi sudah dibuka dengan bismillah + niat
        if pertama.startswith("niat:") and len(baris_list) == 1:
            return f"(niat sesi sudah ditetapkan: {self.niat!r})"

        # Bungkus potongan menjadi program utuh agar lexer/parser yang
        # sama persis dengan program berkas yang mem-parse-nya. Blok
        # 'surah' sudah utuh; potongan lain masuk ke surah REPL.
        if pertama.startswith("surah ") or pertama.startswith("surah\t"):
            sumber = f'bismillah\nniat: {self.niat!r}\n' + teks + "\n"
            geser_baris = 2
        else:
            berindentasi = "\n".join(
                "    " + b if b.strip() else b for b in baris_list)
            sumber = (f'bismillah\nniat: {self.niat!r}\n'
                      f"surah REPL:\n{berindentasi}\n")
            geser_baris = 3
        try:
            program = Parser(lex(sumber)).parse_program()
        except GalatTheOnes as galat:
            if galat.baris and galat.baris > geser_baris:
                galat.baris -= geser_baris
            raise
        # Nomor baris di AST digeser kembali ke baris potongan masukan,
        # supaya galat runtime menunjuk baris yang diketik pengguna.
        program = self._geser_baris_ast(program, geser_baris)
        hasil = None
        for _, _, _, isi in program[2]:
            for pernyataan in isi:
                if pernyataan[0] == "ayat":
                    _, baris, nama, parameter, badan = pernyataan
                    self.interp.ayat[nama] = (parameter, badan, baris)
                elif pernyataan[0] == "expr":
                    nilai = self.interp.nilai_expr(
                        pernyataan[2], self.interp.global_env)
                    if nilai.isi is not None:
                        hasil = format_nilai(nilai)
                        if nilai.haram:
                            hasil += "  [haram — belum terverifikasi]"
                else:
                    self.interp.eksekusi(pernyataan, self.interp.global_env)
        return hasil

    @classmethod
    def _geser_baris_ast(cls, node, geser):
        if isinstance(node, tuple):
            node = tuple(cls._geser_baris_ast(e, geser) for e in node)
            if len(node) > 1 and isinstance(node[0], str) and \
                    isinstance(node[1], int):
                node = (node[0], max(1, node[1] - geser)) + node[2:]
            return node
        if isinstance(node, list):
            return [cls._geser_baris_ast(e, geser) for e in node]
        return node

    def cetak_hisab(self, keluaran):
        print("=== HISAB ===", file=keluaran)
        if self.interp.hisab:
            for i, entri in enumerate(self.interp.hisab, start=1):
                print(f"{i}. {entri['catatan']} "
                      f"[{entri['waktu']} #{entri['hash'][:12]}]",
                      file=keluaran)
        else:
            print("(belum ada catatan)", file=keluaran)


def _membuka_blok(baris):
    isi = baris.strip()
    if not isi.endswith(":"):
        return False
    kata = isi.split(None, 1)[0].rstrip(":")
    return kata in PEMBUKA_BLOK


def _kurung_terbuka(baris_list):
    """True bila masih ada kurung ()/[]/{} yang belum tertutup
    (di luar string), mis. daftar multi-baris."""
    kedalaman = 0
    for baris in baris_list:
        dalam_string = None
        i = 0
        while i < len(baris):
            c = baris[i]
            if dalam_string:
                if c == "\\":
                    i += 2
                    continue
                if c == dalam_string:
                    dalam_string = None
            elif c in "\"'":
                dalam_string = c
            elif c == "#":
                break
            elif c in "([{":
                kedalaman += 1
            elif c in ")]}":
                kedalaman -= 1
            i += 1
    return kedalaman > 0


def jalankan_repl(niat, argumen=None, masukan=None, keluaran=None):
    masukan = masukan if masukan is not None else sys.stdin
    keluaran = keluaran if keluaran is not None else sys.stdout
    sesi = SesiRepl(niat, argumen=argumen)
    print(f"THE ONES v{VERSI} — REPL", file=keluaran)
    print("bismillah", file=keluaran)
    print(f'niat: "{niat}"', file=keluaran)
    print("Ketik :bantuan untuk bantuan, :keluar untuk selesai.",
          file=keluaran)

    potongan = []  # baris blok yang sedang dikumpulkan
    while True:
        prompt = "... " if potongan else ">>> "
        try:
            print(prompt, end="", file=keluaran, flush=True)
            baris = masukan.readline()
        except KeyboardInterrupt:
            print(file=keluaran)
            if potongan:
                potongan = []
                print("(blok dibatalkan)", file=keluaran)
                continue
            break
        if baris == "":  # EOF
            print(file=keluaran)
            break
        baris = baris.rstrip("\n").rstrip("\r")

        if not potongan:
            perintah = baris.strip()
            if perintah in (":keluar", ":exit", ":quit"):
                break
            if perintah == ":bantuan":
                print(BANTUAN, file=keluaran)
                continue
            if perintah == ":hisab":
                sesi.cetak_hisab(keluaran)
                continue
            if perintah.startswith(":"):
                print(f"Perintah tidak dikenal: {perintah} "
                      "(coba :bantuan)", file=keluaran)
                continue
            if not perintah:
                continue
        elif not baris.strip():
            # Baris kosong mengakhiri blok — kecuali kurung masih terbuka.
            if _kurung_terbuka(potongan):
                continue
            baris_list, potongan = potongan, []
            _eksekusi_aman(sesi, baris_list, keluaran)
            continue

        potongan.append(baris)
        if len(potongan) == 1 and not _membuka_blok(baris) \
                and not _kurung_terbuka(potongan):
            baris_list, potongan = potongan, []
            _eksekusi_aman(sesi, baris_list, keluaran)
        # Selain itu: blok/kurung multi-baris, tunggu baris kosong.

    if potongan:  # EOF di tengah blok: jalankan apa adanya
        _eksekusi_aman(sesi, potongan, keluaran)
    sesi.cetak_hisab(keluaran)
    return 0


def _eksekusi_aman(sesi, baris_list, keluaran):
    try:
        hasil = sesi.jalankan_potongan(baris_list)
    except GalatTheOnes as galat:
        print(f"Galat: {galat}", file=keluaran)
        return
    except RecursionError:
        print("Galat: rekursi terlalu dalam", file=keluaran)
        return
    except Exception as galat:  # sesi tidak boleh mati karena satu baris
        nama = type(galat).__name__
        if nama in ("_Kembali", "_Berhenti", "_Lanjut"):
            print("Galat: 'kembali'/'berhenti'/'lanjut' hanya di dalam "
                  "ayat/ulangi", file=keluaran)
        else:
            print(f"Galat: {nama}: {galat}", file=keluaran)
        return
    if hasil is not None:
        print(hasil, file=keluaran)


def main(argv):
    parser = argparse.ArgumentParser(
        description="REPL THE ONES — sesi interaktif")
    parser.add_argument("--niat", default=None,
                        help="niat sesi (tanpa ini: ditanyakan di "
                             "terminal, atau niat bawaan bila di-pipe)")
    parser.add_argument("argumen", nargs="*",
                        help="argumen untuk argumen() (sesudah '--')")
    args = parser.parse_args(argv[1:])
    niat = args.niat
    if not niat:
        if sys.stdin.isatty():
            try:
                niat = input("Niat sesi ini: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                niat = ""
        niat = niat or NIAT_BAWAAN
    return jalankan_repl(niat, argumen=args.argumen)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
