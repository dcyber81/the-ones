#!/usr/bin/env python3
"""Bangun `theones-vm`: satu berkas executable mandiri (standalone).

Merakit dari sumber repo:
  - theones.py          (runtime bootstrap Python, ditempel apa adanya
                         kecuali shebang dan blok `if __name__` terakhirnya)
  - sistem/vm.ones      (mesin virtual bytecode, ditulis dalam THE ONES)
  - sistem/compiler.ones (compiler subset .ones -> .tbc, dalam THE ONES)

Hasilnya `theones-vm` di direktori yang sama: bisa disalin sendirian ke
mana pun dan dijalankan dari direktori mana pun tanpa repo. Satu-satunya
ketergantungan yang tersisa adalah interpreter Python 3 di mesin tujuan
(stdlib saja) — lihat README.md di direktori ini untuk perhitungan
bootstrap yang jujur.

Deterministik: tanpa cap waktu, jadi membangun ulang dari sumber yang
sama menghasilkan berkas yang identik byte-per-byte.

Pakai:
    python3 sistem/vm-standalone/bangun.py          # tulis theones-vm
    python3 sistem/vm-standalone/bangun.py --cek    # gagal bila basi
"""

import hashlib
import stat
import sys
from pathlib import Path

DIREKTORI_INI = Path(__file__).resolve().parent
AKAR_REPO = DIREKTORI_INI.parents[1]  # sistem/vm-standalone -> akar repo
TUJUAN = DIREKTORI_INI / "theones-vm"

# Blok terakhir theones.py yang diganti perekat CLI standalone di bawah.
PENJAGA_MAIN_RUNTIME = (
    '\nif __name__ == "__main__":\n'
    "    sys.exit(main(sys.argv))\n"
)

# Perekat CLI yang ditempel di ekor theones-vm. Ia memakai nama-nama dari
# runtime tertanam di atasnya (jalankan_sumber, GalatTheOnes, VERSI) dan
# dua konstanta sumber tertanam (SUMBER_VM, SUMBER_KOMPILER).
PEREKAT = '''
# ---------------------------------------------------------------------------
# Perekat CLI standalone (dari sistem/vm-standalone/bangun.py)
#
# Di atas baris ini: runtime bootstrap theones.py apa adanya, lalu sumber
# sistem/vm.ones dan sistem/compiler.ones sebagai string tertanam.
# Di bawah: CLI-nya. Program .ones dikompilasi oleh compiler.ones
# tertanam (stdout-nya ditangkap sebagai bytecode), lalu bytecode itu
# dijalankan oleh vm.ones tertanam. Program .tbc langsung ke vm.ones.
# ---------------------------------------------------------------------------

import contextlib
import io
import os
import tempfile

_PETUNJUK = """THE ONES VM standalone — satu berkas, tanpa repo.

Pakai:
    ./theones-vm program.ones [argumen...]    kompilasi lalu jalankan di VM
    ./theones-vm program.tbc [argumen...]     jalankan bytecode di VM
                                              (argumen diteruskan ke
                                              argumen() program)
    ./theones-vm --kompilasi program.ones -o program.tbc
                                              kompilasi saja, tulis .tbc
    ./theones-vm --kompilasi program.ones     kompilasi saja, bytecode ke stdout
    ./theones-vm --versi                      versi
    ./theones-vm --bantuan                    petunjuk ini

Keluar 0 bila sukses; 1 bila berkas tidak terbaca, kompilasi gagal, atau
VM menolak program (mis. data haram sampai ke UCAP); 2 bila cara pakai
salah. Masih butuh Python 3 di mesin ini (stdlib saja)."""


def _jalankan_tertanam(sumber, direktori, argumen):
    """Jalankan program THE ONES tertanam; tangkap stdout-nya.

    Mengembalikan (kode, stdout, pesan_galat_atau_None). Meniru main()
    runtime: batas rekursi besar + thread ber-stack besar, karena
    rekursi ayat THE ONES adalah rekursi Python di bootstrap ini."""
    sys.setrecursionlimit(1000000)
    hasil = {}

    def kerja():
        tangkap = io.StringIO()
        try:
            with contextlib.redirect_stdout(tangkap):
                jalankan_sumber(sumber, direktori=direktori,
                                argumen=argumen)
            hasil["kode"] = 0
        except GalatTheOnes as galat:
            hasil["kode"] = 1
            hasil["galat"] = f"Galat: {galat}"
        except RecursionError:
            hasil["kode"] = 1
            hasil["galat"] = "Galat: rekursi terlalu dalam"
        hasil["keluar"] = tangkap.getvalue()

    try:
        threading.stack_size(512 * 1024 * 1024)
    except (ValueError, RuntimeError):
        pass
    utas = threading.Thread(target=kerja)
    utas.start()
    utas.join()
    return hasil.get("kode", 1), hasil.get("keluar", ""), hasil.get("galat")


def _relatif_ke_cwd(jalur):
    """Jalur relatif dari cwd: baca_berkas() di vm/compiler.ones menolak
    jalur absolut, jadi argumen yang diteruskan selalu relatif terhadap
    direktori kerja (yang juga jadi direktori acuan interpreter)."""
    return os.path.relpath(Path(jalur).resolve(), Path.cwd())


def _kompilasi(jalur_ones):
    """Kompilasi .ones lewat compiler.ones tertanam.

    Mengembalikan (kode, bytecode_atau_None, pesan_galat_atau_None).
    Bytecode sah wajib dibuka BISMILLAH + NIAT; keluaran lain (termasuk
    'GALAT KOMPILER: ...' yang dicetak compiler ke stdout) adalah gagal."""
    kode, keluar, galat = _jalankan_tertanam(
        SUMBER_KOMPILER, str(Path.cwd()), [_relatif_ke_cwd(jalur_ones)])
    baris = [b.strip() for b in keluar.splitlines() if b.strip()]
    sah = (kode == 0 and len(baris) >= 2 and baris[0] == "BISMILLAH"
           and baris[1].startswith("NIAT")
           and "GALAT KOMPILER" not in keluar)
    if not sah:
        return 1, None, galat or keluar.strip() or "kompilasi gagal"
    if not keluar.endswith("\\n"):
        keluar += "\\n"
    return 0, keluar, None


def _jalankan_tbc(jalur_tbc, direktori=None, nama_argumen=None,
                  argumen_program=()):
    """Jalankan .tbc lewat vm.ones tertanam, teruskan stdout-nya.

    vm.ones sendiri selalu keluar 0 (galatnya dicatat di HISAB), jadi di
    sini 'GALAT VM:' di keluaran diterjemahkan jadi kode keluar 1 —
    penolakan mesin harus terlihat oleh shell/skrip pemanggil."""
    kode, keluar, galat = _jalankan_tertanam(
        SUMBER_VM,
        direktori if direktori is not None else str(Path.cwd()),
        [nama_argumen if nama_argumen is not None
         else _relatif_ke_cwd(jalur_tbc)] + list(argumen_program))
    sys.stdout.write(keluar)
    if galat:
        print(galat, file=sys.stderr)
    if kode == 0 and "GALAT VM:" in keluar:
        kode = 1
    return kode


def main_standalone(argv):
    args = argv[1:]
    if not args or args[0] in ("-h", "--help", "--bantuan"):
        print(_PETUNJUK)
        return 0 if args else 2
    if args[0] in ("-v", "--version", "--versi"):
        print(f"THE ONES VM standalone (runtime bootstrap v{VERSI}, "
              "vm.ones + compiler.ones tertanam)")
        return 0

    kompilasi_saja = False
    jalur_keluar = None
    if args[0] == "--kompilasi":
        kompilasi_saja = True
        args = args[1:]
        if len(args) == 3 and args[1] in ("-o", "--output", "--keluar"):
            jalur_keluar = args[2]
            args = args[:1]
    if kompilasi_saja and len(args) != 1:
        print(_PETUNJUK, file=sys.stderr)
        return 2
    if not args:
        print(_PETUNJUK, file=sys.stderr)
        return 2

    jalur = Path(args[0])
    argumen_program = args[1:]
    if not jalur.is_file():
        print(f"Galat: tidak bisa membaca {jalur}: berkas tidak ada",
              file=sys.stderr)
        return 1
    akhiran = jalur.suffix.lower()

    if kompilasi_saja:
        if akhiran != ".ones":
            print("Galat: --kompilasi hanya untuk berkas .ones",
                  file=sys.stderr)
            return 2
        kode, bytecode, galat = _kompilasi(jalur)
        if kode != 0:
            print(galat, file=sys.stderr)
            return kode
        if jalur_keluar is None:
            sys.stdout.write(bytecode)
            return 0
        try:
            Path(jalur_keluar).write_text(bytecode, encoding="utf-8")
        except OSError as galat_tulis:
            print(f"Galat: tidak bisa menulis {jalur_keluar}: "
                  f"{galat_tulis.strerror}", file=sys.stderr)
            return 1
        return 0

    if akhiran == ".tbc":
        return _jalankan_tbc(jalur, argumen_program=argumen_program)
    if akhiran == ".ones":
        kode, bytecode, galat = _kompilasi(jalur)
        if kode != 0:
            print(galat, file=sys.stderr)
            return kode
        # VM membaca bytecode dari berkas (argumen() + baca_berkas),
        # jadi bytecode hasil kompilasi ditulis ke berkas sementara.
        with tempfile.TemporaryDirectory(prefix="theones-vm-") as tmp:
            nama_tbc = jalur.stem + ".tbc"
            (Path(tmp) / nama_tbc).write_text(bytecode, encoding="utf-8")
            return _jalankan_tbc(Path(tmp) / nama_tbc, direktori=tmp,
                                 nama_argumen=nama_tbc,
                                 argumen_program=argumen_program)
    print(f"Galat: akhiran {akhiran or '(tanpa akhiran)'} tidak dikenal; "
          "pakai .ones atau .tbc", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main_standalone(sys.argv))
'''


def _sha256(teks):
    return hashlib.sha256(teks.encode("utf-8")).hexdigest()


def rakit():
    """Rakit isi theones-vm dari sumber repo. Deterministik."""
    runtime = (AKAR_REPO / "theones.py").read_text(encoding="utf-8")
    vm = (AKAR_REPO / "sistem" / "vm.ones").read_text(encoding="utf-8")
    compiler = (AKAR_REPO / "sistem" / "compiler.ones").read_text(
        encoding="utf-8")

    if runtime.startswith("#!"):
        runtime = runtime.split("\n", 1)[1]
    if not runtime.endswith(PENJAGA_MAIN_RUNTIME):
        raise SystemExit(
            "bangun.py: ekor theones.py berubah (blok __main__ tidak "
            "dikenali) — perbarui PENJAGA_MAIN_RUNTIME di bangun.py "
            "sebelum membangun, jangan menebak.")
    runtime = runtime[: -len(PENJAGA_MAIN_RUNTIME)].rstrip() + "\n"

    kepala = (
        "#!/usr/bin/env python3\n"
        '"""THE ONES VM standalone — SATU berkas, tanpa repo.\n'
        "\n"
        "Dihasilkan oleh sistem/vm-standalone/bangun.py; JANGAN diedit\n"
        "langsung — ubah sumbernya lalu bangun ulang:\n"
        "    python3 sistem/vm-standalone/bangun.py\n"
        "\n"
        "Isi berkas ini, berurutan:\n"
        "  1. runtime bootstrap theones.py apa adanya (kecuali shebang\n"
        "     dan blok __main__-nya),\n"
        "  2. sumber sistem/vm.ones + sistem/compiler.ones tertanam\n"
        "     sebagai string (SUMBER_VM, SUMBER_KOMPILER),\n"
        "  3. perekat CLI: .ones dikompilasi compiler tertanam lalu\n"
        "     dijalankan vm tertanam; .tbc langsung ke vm tertanam;\n"
        "     --kompilasi menulis bytecode saja.\n"
        "\n"
        "Ketergantungan tersisa: interpreter Python 3 (stdlib saja).\n"
        "Belum kode mesin native — lihat sistem/vm-standalone/README.md.\n"
        "\n"
        f"sha256 runtime tertanam    {_sha256(runtime)}\n"
        "       (theones.py tanpa shebang dan blok __main__)\n"
        f"sha256 sistem/vm.ones      {_sha256(vm)}\n"
        f"sha256 sistem/compiler.ones {_sha256(compiler)}\n"
        '"""\n'
        "\n"
    )
    tertanam = (
        "\n"
        "# -------------------------------------------------------------------\n"
        "# Sumber THE ONES tertanam (verbatim dari repo; lihat sha256 di atas)\n"
        "# -------------------------------------------------------------------\n"
        "\n"
        f"SUMBER_VM = {vm!r}\n"
        "\n"
        f"SUMBER_KOMPILER = {compiler!r}\n"
    )
    return kepala + runtime + tertanam + PEREKAT


def main(argv):
    isi = rakit()
    if "--cek" in argv[1:]:
        if TUJUAN.is_file() and TUJUAN.read_text(encoding="utf-8") == isi:
            print(f"theones-vm mutakhir ({len(isi.encode('utf-8'))} byte)")
            return 0
        print("theones-vm basi/hilang — jalankan bangun.py tanpa --cek",
              file=sys.stderr)
        return 1
    TUJUAN.write_text(isi, encoding="utf-8")
    TUJUAN.chmod(TUJUAN.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP
                 | stat.S_IXOTH)
    print(f"tertulis {TUJUAN} ({len(isi.encode('utf-8'))} byte, "
          f"sha256 {_sha256(isi)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
