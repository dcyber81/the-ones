#!/usr/bin/env python3
"""Debugger THE ONES — berhenti, melangkah, dan mengintip amanah.

Penggunaan:
    python3 alat/debug.py program.ones [argumen...]

Program berhenti sebelum pernyataan pertama. Perintah dibaca dari
stdin (bisa di-script untuk tes), satu per baris:

    b <baris>       pasang breakpoint di baris itu
    hapus <baris>   cabut breakpoint
    langkah | s     jalankan satu pernyataan, berhenti di berikutnya
    jalan | c       jalan terus sampai breakpoint berikutnya
    lihat <nama>    intip satu variabel: nilai, halal/haram, amanah
    variabel        daftar semua variabel yang terlihat
    keluar | q      hentikan sesi
    bantuan         daftar perintah ini

EOF pada stdin berarti 'jalan' sampai selesai (tidak menggantung).
Hisab program tetap tercatat seperti jalan biasa — debugger tidak
menyembunyikan jejak.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from theones import (GalatTheOnes, Interpreter, Nilai, Parser,  # noqa: E402
                     format_nilai, lex)


class _KeluarDebug(Exception):
    pass


def _label(nilai, amanah):
    tanda = []
    if amanah:
        tanda.append("amanah")
    if isinstance(nilai, Nilai):
        tanda.append("haram" if nilai.haram else "halal")
        if nilai.terverifikasi:
            tanda.append("terverifikasi")
        if nilai.luar:
            tanda.append("dari luar")
    return ", ".join(tanda) or "-"


def _isi(nilai):
    return nilai.isi if isinstance(nilai, Nilai) else nilai


class InterpreterDebug(Interpreter):
    def __init__(self, *args, masukan=None, keluaran=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.breakpoints = set()
        self.mode = "langkah"   # berhenti di pernyataan pertama
        self.masukan = masukan if masukan is not None else sys.stdin
        self.keluaran = keluaran if keluaran is not None else sys.stdout
        self.sumber_baris = []

    def cetak(self, teks=""):
        print(teks, file=self.keluaran, flush=True)

    # -- hook: dipanggil sebelum tiap pernyataan -------------------------
    def eksekusi(self, node, env):
        jenis, baris = node[0], node[1]
        berhenti = (
            baris in self.breakpoints
            or (self.mode == "langkah"
                and jenis not in ("ayat", "kelas")))
        if berhenti:
            self._berhenti(node, env)
        return super().eksekusi(node, env)

    def _berhenti(self, node, env):
        baris = node[1]
        teks = ""
        if 1 <= baris <= len(self.sumber_baris):
            teks = self.sumber_baris[baris - 1].strip()
        self.cetak(f"[debug] berhenti di baris {baris}: {teks}")
        while True:
            self.cetak("[debug] perintah (bantuan untuk daftar):")
            perintah = self.masukan.readline()
            if not perintah:            # EOF: jalan sampai selesai
                self.mode = "jalan"
                return
            perintah = perintah.strip()
            if not perintah:
                continue
            bagian = perintah.split()
            kata, sisa = bagian[0], bagian[1:]
            if kata in ("langkah", "s", "step"):
                self.mode = "langkah"
                return
            if kata in ("jalan", "c", "continue"):
                self.mode = "jalan"
                return
            if kata in ("keluar", "q", "quit"):
                raise _KeluarDebug()
            if kata == "b" and sisa and sisa[0].isdigit():
                self.breakpoints.add(int(sisa[0]))
                self.cetak(f"[debug] breakpoint di baris {sisa[0]}")
            elif kata == "hapus" and sisa and sisa[0].isdigit():
                self.breakpoints.discard(int(sisa[0]))
                self.cetak(f"[debug] breakpoint baris {sisa[0]} "
                           "dicabut")
            elif kata in ("lihat", "print", "p") and sisa:
                self._lihat(sisa[0], env)
            elif kata in ("variabel", "vars"):
                self._variabel(env)
            elif kata in ("bantuan", "help", "?"):
                self.cetak(__doc__.strip())
            else:
                self.cetak(f"[debug] perintah tidak dikenal: "
                           f"{perintah!r} (ketik 'bantuan')")

    def _lihat(self, nama, env):
        ada = env.cari(nama)
        if ada is None:
            self.cetak(f"[debug] '{nama}' tidak ada di ruang "
                       "lingkup ini")
            return
        nilai, amanah = ada
        self.cetak(f"[debug] {nama} = {format_nilai(_isi(nilai))} "
                   f"[{_label(nilai, amanah)}]")

    def _variabel(self, env):
        terlihat = {}
        ruang = env
        while ruang is not None:
            for nama, (nilai, amanah) in ruang.variabel.items():
                terlihat.setdefault(nama, (nilai, amanah))
            ruang = ruang.induk
        if not terlihat:
            self.cetak("[debug] (belum ada variabel)")
            return
        for nama in sorted(terlihat):
            nilai, amanah = terlihat[nama]
            self.cetak(f"[debug] {nama} = "
                       f"{format_nilai(_isi(nilai))} "
                       f"[{_label(nilai, amanah)}]")


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) == 2 else 2
    berkas = Path(argv[1])
    try:
        sumber = berkas.read_text(encoding="utf-8")
    except OSError as galat:
        print(f"Galat: tidak bisa membaca {argv[1]}: "
              f"{galat.strerror}", file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print(f"Galat: {argv[1]} bukan teks UTF-8 yang sah",
              file=sys.stderr)
        return 1
    try:
        program = Parser(lex(sumber)).parse_program()
        interp = InterpreterDebug(
            direktori=str(berkas.resolve().parent),
            argumen=argv[2:])
        interp.sumber_baris = sumber.splitlines()
        interp.jalankan(program)
    except _KeluarDebug:
        print("[debug] sesi dihentikan pengguna")
        return 0
    except GalatTheOnes as galat:
        print(f"Galat: {galat}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
