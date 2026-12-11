#!/usr/bin/env python3
"""Formatter THE ONES — rapikan indentasi berkas .ones tanpa mengubah makna.

Penggunaan:
    python3 alat/format.py berkas.ones          # cetak hasil ke stdout
    python3 alat/format.py berkas.ones --tulis  # tulis kembali ke berkas
    python3 alat/format.py berkas.ones --cek    # exit 1 bila belum rapi

Yang dirapikan:
  - indentasi konsisten 4 spasi per tingkat blok,
  - spasi/tab di akhir baris dibuang,
  - baris kosong beruntun diciutkan menjadi maksimal satu,
  - satu newline di akhir berkas.

Yang TIDAK diubah: isi baris (termasuk spasi di dalam teks/string dan
jarak antar-token), urutan baris, dan komentar. Baris lanjutan di dalam
kurung ()/[]/{} (daftar/kamus/argumen multi-baris) diindentasi satu
tingkat lebih dalam dari pernyataannya; isinya tidak disentuh.

Tingkat blok ditentukan dari struktur blok (baris berakhir ':' membuka
blok; 'selain', 'selain jika', dan 'jika_gagal' menutup satu tingkat
sebelum membuka lagi) yang dipadukan dengan indentasi asal, sehingga
makna program tidak berubah: hubungan menjorok/keluar antarbaris yang
dilihat lexer tetap sama, hanya lebarnya yang diseragamkan menjadi
kelipatan 4. Formatter ini idempoten: memformat hasil format tidak
mengubah apa pun.
"""

import re
import sys
from pathlib import Path

LEBAR = 4
# Baris yang menutup blok sebelumnya lalu membuka blok baru.
_KATA_DEDENT = ("selain", "jika_gagal")


def _pisah_komentar(baris):
    """Kembalikan bagian kode sebelum komentar '#' di luar string."""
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
            return baris[:i]
        i += 1
    return baris


def _delta_kurung(kode):
    """Perubahan kedalaman kurung ()/[]/{} pada sebaris kode,
    mengabaikan kurung di dalam string."""
    delta = 0
    dalam_string = None
    i = 0
    while i < len(kode):
        c = kode[i]
        if dalam_string:
            if c == "\\":
                i += 2
                continue
            if c == dalam_string:
                dalam_string = None
        elif c in "\"'":
            dalam_string = c
        elif c in "([{":
            delta += 1
        elif c in ")]}":
            delta -= 1
        i += 1
    return delta


def _indent_asal(baris):
    """Lebar indentasi asal (tab dihitung 4, sama seperti lexer)."""
    awal = baris[:len(baris) - len(baris.lstrip(" \t"))]
    return len(awal.expandtabs(LEBAR))


def _tingkat_dari_indent(tumpukan, indent):
    """Tingkat blok untuk indentasi asal tertentu, tanpa mengubah
    tumpukan. Tumpukan[level] = indentasi asal tingkat itu."""
    tingkat = 0
    for i, nilai in enumerate(tumpukan):
        if indent >= nilai:
            tingkat = i
    return tingkat


def format_sumber(sumber):
    """Kembalikan sumber .ones yang sudah dirapikan (string)."""
    hasil = []
    tumpukan = [0]          # indentasi asal tiap tingkat blok
    kedalaman_kurung = 0    # >0: baris lanjutan di dalam kurung
    tingkat_pernyataan = 0  # tingkat pernyataan yang sedang dilanjutkan
    prev_membuka = False    # baris kode sebelumnya membuka blok (':')
    prev_tingkat = 0
    kosong_tertunda = 0     # baris kosong yang menunggu (maks. 1 dicetak)

    for baris_mentah in sumber.splitlines():
        isi = baris_mentah.strip()
        if not isi:
            kosong_tertunda += 1
            continue
        if hasil and kosong_tertunda:
            hasil.append("")
        kosong_tertunda = 0

        indent = _indent_asal(baris_mentah)
        kode = _pisah_komentar(isi).rstrip()
        komentar_saja = not kode or isi.startswith("tafsir:")

        if kedalaman_kurung > 0:
            # Baris lanjutan daftar/kamus/argumen multi-baris: satu
            # tingkat lebih dalam dari pernyataannya, isi utuh.
            tingkat = tingkat_pernyataan + 1
            hasil.append(" " * (LEBAR * tingkat) + isi)
            kedalaman_kurung = max(0, kedalaman_kurung + _delta_kurung(kode))
            continue

        if komentar_saja:
            # Komentar/tafsir tidak mengubah struktur blok (lexer pun
            # melewatinya). Indentasinya mengikuti konteks: di dalam
            # blok yang baru dibuka ia masuk ke blok itu.
            if prev_membuka:
                tingkat = prev_tingkat + 1
            else:
                tingkat = _tingkat_dari_indent(tumpukan, indent)
            hasil.append(" " * (LEBAR * tingkat) + isi)
            continue

        kata_pertama = re.split(r"[\s(:]", isi, maxsplit=1)[0]
        if kata_pertama in _KATA_DEDENT:
            # selain / selain jika / jika_gagal: sejajar dengan
            # jika/tawakkal pasangannya, lalu membuka blok baru.
            if indent in tumpukan:
                tingkat = tumpukan.index(indent)
            elif indent > tumpukan[-1]:
                # Terindentasi sedalam isi blok: tutup satu tingkat.
                tingkat = max(0, len(tumpukan) - 2)
            else:
                while len(tumpukan) > 1 and tumpukan[-1] > indent:
                    tumpukan.pop()
                tingkat = len(tumpukan) - 1
            tumpukan = tumpukan[:tingkat + 1]
            tumpukan[tingkat] = indent
        else:
            if indent > tumpukan[-1]:
                tumpukan.append(indent)
            else:
                while len(tumpukan) > 1 and tumpukan[-1] > indent:
                    tumpukan.pop()
                if tumpukan[-1] < indent:
                    tumpukan.append(indent)
            tingkat = len(tumpukan) - 1
            if prev_membuka and tingkat <= prev_tingkat:
                # Isi blok yang ditulis rata kiri: perbaiki masuk
                # ke blok yang baru dibuka.
                tingkat = prev_tingkat + 1
                while len(tumpukan) < tingkat:
                    tumpukan.append(indent)
                tumpukan = tumpukan[:tingkat] + [indent]

        hasil.append(" " * (LEBAR * tingkat) + isi)
        tingkat_pernyataan = tingkat
        kedalaman_kurung = max(0, _delta_kurung(kode))
        prev_membuka = kode.endswith(":") and kedalaman_kurung == 0
        prev_tingkat = tingkat

    if not hasil:
        return ""
    return "\n".join(hasil) + "\n"


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    opsi = {a for a in argv[1:] if a.startswith("--")}
    if len(args) != 1 or opsi - {"--tulis", "--cek"} or \
            "--tulis" in opsi and "--cek" in opsi:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    berkas = Path(args[0])
    try:
        sumber = berkas.read_text(encoding="utf-8")
    except OSError as galat:
        print(f"Galat: tidak bisa membaca {berkas}: {galat.strerror}",
              file=sys.stderr)
        return 1
    rapi = format_sumber(sumber)
    if "--cek" in opsi:
        if rapi != sumber:
            print(f"{berkas}: belum rapi (jalankan dengan --tulis)")
            return 1
        print(f"{berkas}: sudah rapi")
        return 0
    if "--tulis" in opsi:
        if rapi != sumber:
            berkas.write_text(rapi, encoding="utf-8")
            print(f"{berkas}: dirapikan")
        else:
            print(f"{berkas}: sudah rapi, tidak diubah")
        return 0
    sys.stdout.write(rapi)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
