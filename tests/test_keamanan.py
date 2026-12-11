#!/usr/bin/env python3
"""Tes regresi keamanan THE ONES — jawaban atas kritik fatal:

1. halal() relabel satu baris sudah dihapus; taubat() hanya sesudah
   tabayyun(x, pemeriksa).
2. baca_berkas/tulis_berkas sandbox folder program (../ ditolak).
3. amanah beku mendalam: alias tidak bisa mengubah isi.
4. taubat(x, konteks) sanitasi sql/shell/html/teks.
6. hisab timestamp + log persisten berantai hash + verifikasi.
7. closure (ayat menangkap variabel) + tulis_berkas.

Jalankan:  python3 tests/test_keamanan.py
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INTERPRETER = ROOT / "theones.py"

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


def jalankan(sumber, direktori=None, argumen=(), env=None):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(direktori or tmp)
        berkas = folder / "prog.ones"
        berkas.write_text(sumber, encoding="utf-8")
        lingkungan = dict(os.environ)
        lingkungan.setdefault("THEONES_HISAB_LOG",
                              str(folder / "hisab.log"))
        if env:
            lingkungan.update(env)
        hasil = subprocess.run(
            [sys.executable, str(INTERPRETER), str(berkas),
             *[str(a) for a in argumen]],
            capture_output=True, text=True, timeout=60,
            cwd=ROOT, env=lingkungan)
        return hasil.returncode, hasil.stdout, hasil.stderr


def program(badan, pemeriksa=True):
    cek_ayat = (
        '    ayat pemeriksa(x):\n'
        '        kembali panjang(teks(x)) > 0\n') if pemeriksa else ''
    isi = "\n".join("        " + b for b in badan)
    return (f'bismillah\nniat: "uji keamanan"\nsurah Uji:\n'
            f'{cek_ayat}    ayat utama:\n{isi}\n')


print("== 1. Tidak ada relabel satu baris ==")
for nama, badan in [
        ("halal() dihapus", ['ucap(halal(haram("x")))']),
        ("taubat tanpa pemeriksa ditolak",
         ['data = haram("x")', 'ucap(taubat(data))']),
        ("tabayyun tanpa pemeriksa tidak membuka taubat",
         ['data = haram("x")', 'tabayyun(data)', 'ucap(taubat(data))']),
        ("pemeriksa menolak -> taubat tetap ditolak",
         ['data = haram("x")',
          'ayat penolak(y):', '    kembali salah',
          'tabayyun(data, penolak)', 'ucap(taubat(data))']),
]:
    # ayat bersarang di dalam utama: indentasi badan program() rata;
    # bentuk penolak ditulis manual di bawah bila perlu.
    if nama.startswith("pemeriksa menolak"):
        sumber = ('bismillah\nniat: "uji"\nsurah Uji:\n'
                  '    ayat penolak(x):\n        kembali salah\n'
                  '    ayat utama:\n'
                  '        data = haram("x")\n'
                  '        tabayyun(data, penolak)\n'
                  '        ucap(taubat(data))\n')
        kode, keluar, galat = jalankan(sumber)
    else:
        kode, keluar, galat = jalankan(program(badan))
    cek(nama, kode != 0, f"exit={kode} keluar={keluar!r} galat={galat!r}")

kode, keluar, galat = jalankan(program([
    'data = haram("halo")',
    'jika tabayyun(data, pemeriksa) maka:',
    '    ucap(taubat(data))',
]))
cek("tabayyun(x, pemeriksa) lalu taubat membuka jalan sah",
    kode == 0 and "halo" in keluar, galat)

print("== 2. Sandbox berkas ==")
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "rahasia.txt").write_text("RAHASIA", encoding="utf-8")
    sub = tmp / "sub"
    sub.mkdir()
    (sub / "data.txt").write_text("isi dalam", encoding="utf-8")
    for nama, badan, harus_gagal in [
            ("baca ../ ditolak",
             ['data = baca_berkas("../rahasia.txt")',
              'tabayyun(data, pemeriksa)', 'ucap(taubat(data))'], True),
            ("baca absolut ditolak",
             ['ucap(baca_berkas("/etc/passwd"))'], True),
            ("baca di dalam folder boleh",
             ['data = baca_berkas("data.txt")',
              'tabayyun(data, pemeriksa)', 'ucap(taubat(data))'], False),
            ("tulis ../ ditolak",
             ['tulis_berkas("../jahat.txt", "x")'], True),
            ("tulis di dalam folder boleh",
             ['tulis_berkas("keluar.txt", "salam")',
              'ucap("tertulis")'], False),
            ("tulis data haram ditolak",
             ['tulis_berkas("keluar.txt", haram("kotor"))'], True),
    ]:
        kode, keluar, galat = jalankan(program(badan), direktori=sub)
        if harus_gagal:
            cek(nama, kode != 0 and "RAHASIA" not in keluar,
                f"exit={kode} keluar={keluar!r} galat={galat!r}")
        else:
            cek(nama, kode == 0, f"exit={kode} galat={galat!r}")
    cek("tulis_berkas benar-benar menulis",
        (sub / "keluar.txt").read_text(encoding="utf-8") == "salam")

print("== 3. Amanah beku mendalam (alias) ==")
for nama, badan in [
        ("alias daftar indeks",
         ['amanah t = [1, 2]', 'b = t', 'b[0] = 99']),
        ("alias kamus kunci",
         ['amanah t = {"k": 1}', 'b = t', 'b["k"] = 99']),
        ("alias bersarang",
         ['amanah t = {"k": [1]}', 'b = t["k"]', 'b[0] = 99']),
        ("tambah alias ditolak",
         ['amanah t = [1]', 'b = t', 'ucap(tambah(b, 2))']),
]:
    kode, keluar, galat = jalankan(program(badan))
    cek(nama, kode != 0 and "amanah" in galat,
        f"exit={kode} keluar={keluar!r} galat={galat!r}")
kode, keluar, galat = jalankan(program([
    'asal = [1, 2]', 'amanah t = asal', 'asal[0] = 99',
    'ucap(t)', 'ucap(asal)',
]))
cek("amanah salinan beku; aslinya tetap bisa diubah",
    kode == 0 and "[1, 2]" in keluar and "[99, 2]" in keluar, galat)

print("== 4. Sanitasi per konteks ==")
kode, keluar, galat = jalankan(program([
    'data = haram("\'; DROP TABLE users; --")',
    'tabayyun(data, pemeriksa)',
    'ucap(taubat(data, "sql"))',
    'data2 = haram("$(rm -rf /) `id`")',
    'tabayyun(data2, pemeriksa)',
    'ucap(taubat(data2, "shell"))',
    'data3 = haram("<script>alert(1)</script>")',
    'tabayyun(data3, pemeriksa)',
    'ucap(taubat(data3, "html"))',
]))
baris = keluar.splitlines()
cek("sql: kutip digandakan, ; dan -- dibuang",
    kode == 0 and baris and ";" not in baris[0] and "--" not in baris[0]
    and "''" in baris[0], keluar)
cek("shell: satu argumen terkutip aman",
    len(baris) > 1 and baris[1].startswith("'")
    and baris[1].endswith("'"), keluar)
cek("html: tag diescape",
    len(baris) > 2 and "<script>" not in baris[2]
    and "&lt;script&gt;" in baris[2], keluar)
kode, keluar, galat = jalankan(program([
    'data = haram("x")', 'tabayyun(data, pemeriksa)',
    'ucap(taubat(data, "aneh"))',
]))
cek("konteks taubat tidak dikenal ditolak", kode != 0, galat)

print("== 6. Hisab timestamp + rantai hash persisten ==")
with tempfile.TemporaryDirectory() as tmp:
    log = Path(tmp) / "hisab.log"
    sumber = program(['hisab.catat("pertama")', 'hisab.catat("kedua")',
                      'ucap(hisab.verifikasi())'])
    kode, keluar, galat = jalankan(
        sumber, env={"THEONES_HISAB_LOG": str(log)})
    entri = [json.loads(b) for b in
             log.read_text(encoding="utf-8").splitlines() if b.strip()]
    cek("hisab tercetak dengan timestamp + hash",
        kode == 0 and "1. pertama [" in keluar and "#" in keluar
        and "benar" in keluar, keluar + galat)
    cek("log hisab berantai (sebelum = hash entri lalu)",
        len(entri) == 2 and entri[1]["sebelum"] == entri[0]["hash"]
        and all("waktu" in e and "hash" in e for e in entri), str(entri))
    # Rantai dilanjutkan antarjalan, bukan dimulai ulang.
    kode, keluar, galat = jalankan(
        program(['hisab.catat("ketiga")']),
        env={"THEONES_HISAB_LOG": str(log)})
    entri = [json.loads(b) for b in
             log.read_text(encoding="utf-8").splitlines() if b.strip()]
    cek("rantai hisab dilanjutkan antarjalan",
        len(entri) == 3 and entri[2]["sebelum"] == entri[1]["hash"],
        str(entri))
    # Tamper: ubah catatan lama -> verifikasi gagal.
    entri[0]["catatan"] = "diubah diam-diam"
    log.write_text("\n".join(json.dumps(e) for e in entri) + "\n",
                   encoding="utf-8")
    kode, keluar, galat = jalankan(
        program(['ucap(hisab.verifikasi())']),
        env={"THEONES_HISAB_LOG": str(log)})
    cek("hisab.verifikasi menangkap tamper",
        kode == 0 and "salah" in keluar, keluar + galat)

print("== 7. Closure ==")
kode, keluar, galat = jalankan(
    'bismillah\nniat: "uji closure"\nsurah Uji:\n'
    '    ayat buat_pengali(faktor):\n'
    '        ayat kali(x):\n'
    '            kembali x * faktor\n'
    '        kembali kali\n'
    '    ayat utama:\n'
    '        kali10 = buat_pengali(10)\n'
    '        kali3 = buat_pengali(3)\n'
    '        ucap(kali10(4) + kali3(4))\n')
cek("closure menangkap variabel definisinya",
    kode == 0 and "52" in keluar, keluar + galat)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
