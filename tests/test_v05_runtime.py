#!/usr/bin/env python3
"""Tes runtime v0.5 lane A THE ONES:

1. Hisab bertanda HMAC-SHA256 (THEONES_HISAB_KEY /
   THEONES_HISAB_KEY_FILE / hisab.key di samping log): rantai yang
   ditulis ulang tanpa kunci terdeteksi; tanpa kunci verifikasi
   hanya memeriksa rantai (jujur, tamper-evident saja).
2. ambil_url dengan tabayyun: https saja (pengecualian uji
   http://127.0.0.1 / http://localhost), hasil selalu haram,
   penjaga SSRF (IP non-publik ditolak, termasuk pengalihan),
   batas 5 detik dan 1 MB. Server uji lokal 127.0.0.1 saja —
   tidak ada panggilan jaringan luar.
3. kelas sebagai objek amanah: medan / amanah medan / metode ayat,
   instansiasi posisional, baca/tulis medan, medan amanah tidak
   bisa diubah.

Jalankan:  python3 tests/test_v05_runtime.py
"""

import hashlib
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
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


def jalankan(sumber, direktori=None, env=None):
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(direktori or tmp)
        berkas = folder / "prog.ones"
        berkas.write_text(sumber, encoding="utf-8")
        lingkungan = dict(os.environ)
        # Isolasi kunci hisab dari lingkungan luar: tes menentukan
        # sendiri ada/tidaknya kunci.
        for kunci_env in ("THEONES_HISAB_KEY",
                          "THEONES_HISAB_KEY_FILE"):
            lingkungan.pop(kunci_env, None)
        lingkungan["THEONES_HISAB_LOG"] = str(folder / "hisab.log")
        if env:
            lingkungan.update(env)
        hasil = subprocess.run(
            [sys.executable, str(INTERPRETER), str(berkas)],
            capture_output=True, text=True, timeout=60,
            cwd=ROOT, env=lingkungan)
        return hasil.returncode, hasil.stdout, hasil.stderr


def program(badan):
    """badan: baris-baris di dalam ayat utama (indentasi relatif)."""
    isi = "\n".join("        " + b for b in badan)
    return ('bismillah\nniat: "uji v0.5"\nsurah Uji:\n'
            '    ayat pemeriksa(x):\n'
            '        kembali panjang(teks(x)) > 0\n'
            f'    ayat utama:\n{isi}\n')


def program_kelas(isi_utama):
    isi = "\n".join("        " + b for b in isi_utama)
    return ('bismillah\nniat: "uji kelas"\nsurah Uji:\n'
            '    kelas Dompet:\n'
            '        amanah medan pemilik\n'
            '        medan saldo\n'
            '        ayat setor(self, jumlah):\n'
            '            self.saldo = self.saldo + jumlah\n'
            '            kembali self.saldo\n'
            '        ayat ringkas(self):\n'
            '            kembali self.pemilik + ": " + teks(self.saldo)\n'
            f'    ayat utama:\n{isi}\n')


# ---------------------------------------------------------------------------
print("== 1. Hisab bertanda HMAC ==")
KUNCI = "kunci-uji-hisab-jangan-dicetak"
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    log = tmp / "hisab.log"
    env_kunci = {"THEONES_HISAB_LOG": str(log),
                 "THEONES_HISAB_KEY": KUNCI}
    kode, keluar, galat = jalankan(
        program(['hisab.catat("pertama")', 'hisab.catat("kedua")',
                 'ucap(hisab.verifikasi())']),
        direktori=tmp, env=env_kunci)
    entri = [json.loads(b) for b in
             log.read_text(encoding="utf-8").splitlines() if b.strip()]
    cek("entri hisab bertanda + verifikasi benar",
        kode == 0 and "benar" in keluar
        and len(entri) == 2
        and all(len(e.get("tanda", "")) == 64 for e in entri),
        keluar + galat + str(entri))
    cek("kunci hisab tidak pernah dicetak/ditulis",
        KUNCI not in keluar and KUNCI not in galat
        and KUNCI not in log.read_text(encoding="utf-8"))

    # Penyerang tanpa kunci menulis ulang catatan DAN memperbaiki
    # rantai hash-nya: rantai tampak utuh, tanda tidak bisa dipalsu.
    entri[0]["catatan"] = "diubah penyerang"
    entri[0]["hash"] = hashlib.sha256(
        f"{entri[0]['sebelum']}|{entri[0]['waktu']}|"
        f"{entri[0]['catatan']}".encode()).hexdigest()
    entri[1]["sebelum"] = entri[0]["hash"]
    entri[1]["hash"] = hashlib.sha256(
        f"{entri[1]['sebelum']}|{entri[1]['waktu']}|"
        f"{entri[1]['catatan']}".encode()).hexdigest()
    log.write_text("\n".join(json.dumps(e) for e in entri) + "\n",
                   encoding="utf-8")
    kode, keluar, galat = jalankan(
        program(['ucap(hisab.verifikasi())']),
        direktori=tmp, env=env_kunci)
    cek("rantai ditulis ulang tanpa kunci terdeteksi tanda",
        kode == 0 and "salah" in keluar, keluar + galat)
    kode, keluar, galat = jalankan(
        program(['ucap(hisab.verifikasi())']),
        direktori=tmp, env={"THEONES_HISAB_LOG": str(log)})
    cek("tanpa kunci: hanya rantai diperiksa (jujur, bukan bukti)",
        kode == 0 and "benar" in keluar, keluar + galat)

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    log = tmp / "hisab.log"
    # Log lama tanpa tanda, lalu kunci dipasang: verifikasi gagal.
    jalankan(program(['hisab.catat("lama")']), direktori=tmp,
             env={"THEONES_HISAB_LOG": str(log)})
    entri = [json.loads(b) for b in
             log.read_text(encoding="utf-8").splitlines() if b.strip()]
    cek("tanpa kunci entri tidak bertanda (kompatibel v0.4)",
        len(entri) == 1 and "tanda" not in entri[0], str(entri))
    kode, keluar, galat = jalankan(
        program(['ucap(hisab.verifikasi())']), direktori=tmp,
        env={"THEONES_HISAB_LOG": str(log),
             "THEONES_HISAB_KEY": KUNCI})
    cek("kunci ada tapi tanda hilang -> verifikasi gagal",
        kode == 0 and "salah" in keluar, keluar + galat)
    # Kunci salah pada log bertanda juga gagal.
    log2 = tmp / "hisab2.log"
    jalankan(program(['hisab.catat("bertanda")']), direktori=tmp,
             env={"THEONES_HISAB_LOG": str(log2),
                  "THEONES_HISAB_KEY": KUNCI})
    kode, keluar, galat = jalankan(
        program(['ucap(hisab.verifikasi())']), direktori=tmp,
        env={"THEONES_HISAB_LOG": str(log2),
             "THEONES_HISAB_KEY": "kunci-lain"})
    cek("kunci salah -> verifikasi gagal",
        kode == 0 and "salah" in keluar, keluar + galat)
    # Berkas kunci eksplisit.
    berkas_kunci = tmp / "kunci.txt"
    berkas_kunci.write_text(KUNCI + "\n", encoding="utf-8")
    log3 = tmp / "hisab3.log"
    kode, keluar, galat = jalankan(
        program(['hisab.catat("dari berkas kunci")',
                 'ucap(hisab.verifikasi())']),
        direktori=tmp,
        env={"THEONES_HISAB_LOG": str(log3),
             "THEONES_HISAB_KEY_FILE": str(berkas_kunci)})
    entri3 = [json.loads(b) for b in
              log3.read_text(encoding="utf-8").splitlines() if b.strip()]
    cek("THEONES_HISAB_KEY_FILE dipakai menandatangani",
        kode == 0 and "benar" in keluar
        and len(entri3[0].get("tanda", "")) == 64, keluar + galat)
    # hisab.key di samping log.
    (tmp / "hisab.key").write_text(KUNCI, encoding="utf-8")
    log4 = tmp / "hisab4.log"
    kode, keluar, galat = jalankan(
        program(['hisab.catat("kunci samping log")',
                 'ucap(hisab.verifikasi())']),
        direktori=tmp, env={"THEONES_HISAB_LOG": str(log4)})
    entri4 = [json.loads(b) for b in
              log4.read_text(encoding="utf-8").splitlines() if b.strip()]
    cek("hisab.key di samping log dipakai menandatangani",
        kode == 0 and "benar" in keluar
        and len(entri4[0].get("tanda", "")) == 64, keluar + galat)

# ---------------------------------------------------------------------------
print("== 2. ambil_url dengan tabayyun (server lokal) ==")


class Penangan(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        try:
            if self.path == "/halo":
                badan = "assalamualaikum dari server lokal".encode()
                self.send_response(200)
            elif self.path == "/besar":
                badan = b"a" * (1024 * 1024 + 100)
                self.send_response(200)
            elif self.path == "/lambat":
                time.sleep(6)
                badan = b"terlambat"
                self.send_response(200)
            elif self.path == "/alih-privat":
                self.send_response(302)
                self.send_header("Location",
                                 "https://10.0.0.1/rahasia")
                self.end_headers()
                return
            elif self.path == "/alih-halo":
                self.send_response(302)
                self.send_header("Location", "/halo")
                self.end_headers()
                return
            else:
                badan = b"tidak ada"
                self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(badan)))
            self.end_headers()
            self.wfile.write(badan)
        except (BrokenPipeError, ConnectionResetError):
            pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Penangan)
server.daemon_threads = True
port = server.server_address[1]
utas = threading.Thread(target=server.serve_forever, daemon=True)
utas.start()
dasar = f"http://127.0.0.1:{port}"

try:
    kode, keluar, galat = jalankan(program([
        f'data = ambil_url("{dasar}/halo")',
        'jika tabayyun(data, pemeriksa) maka:',
        '    ucap(taubat(data))',
    ]))
    cek("ambil_url lokal + tabayyun/taubat membuka jalan sah",
        kode == 0
        and "assalamualaikum dari server lokal" in keluar,
        keluar + galat)

    kode, keluar, galat = jalankan(program([
        f'data = ambil_url("http://localhost:{port}/halo")',
        'tabayyun(data, pemeriksa)',
        'ucap(taubat(data))',
    ]))
    cek("pengecualian uji http://localhost boleh",
        kode == 0 and "assalamualaikum" in keluar, keluar + galat)

    kode, keluar, galat = jalankan(program([
        f'ucap(ambil_url("{dasar}/halo"))',
    ]))
    cek("hasil ambil_url haram: ucap langsung ditolak",
        kode != 0 and "haram" in galat, keluar + galat)

    for nama, badan in [
            ("http non-lokal ditolak (https saja)",
             ['ucap(ambil_url("http://example.com/"))']),
            ("skema ftp ditolak",
             ['ucap(ambil_url("ftp://example.com/berkas"))']),
            ("https port bukan 443 ditolak",
             ['ucap(ambil_url("https://example.com:8443/"))']),
            ("https://127.0.0.1 ditolak penjaga SSRF",
             ['ucap(ambil_url("https://127.0.0.1/rahasia"))']),
            ("https://10.0.0.1 ditolak penjaga SSRF",
             ['ucap(ambil_url("https://10.0.0.1/rahasia"))']),
            ("https://[::1] ditolak penjaga SSRF",
             ['ucap(ambil_url("https://[::1]/rahasia"))']),
            ("URL haram ditolak sebelum diambil",
             [f'ucap(ambil_url(haram("{dasar}/halo")))']),
            ("URL berisi spasi ditolak",
             [f'ucap(ambil_url("{dasar}/halo jahat"))']),
            ("pengalihan ke IP privat ditolak",
             [f'ucap(ambil_url("{dasar}/alih-privat"))']),
            ("isi melebihi 1 MB ditolak",
             [f'ucap(ambil_url("{dasar}/besar"))']),
            ("HTTP 404 adalah galat",
             [f'ucap(ambil_url("{dasar}/tidak-ada"))']),
    ]:
        kode, keluar, galat = jalankan(program(badan))
        cek(nama, kode != 0, f"exit={kode} keluar={keluar!r} "
                             f"galat={galat!r}")

    kode, keluar, galat = jalankan(program([
        f'data = ambil_url("{dasar}/alih-halo")',
        'tabayyun(data, pemeriksa)',
        'ucap(taubat(data))',
    ]))
    cek("pengalihan lokal yang sah diikuti",
        kode == 0 and "assalamualaikum" in keluar, keluar + galat)

    mulai = time.monotonic()
    kode, keluar, galat = jalankan(program([
        f'ucap(ambil_url("{dasar}/lambat"))',
    ]))
    durasi = time.monotonic() - mulai
    cek("batas waktu 5 detik ditegakkan",
        kode != 0 and "batas waktu" in galat and 4 <= durasi < 9,
        f"durasi={durasi:.1f} galat={galat!r}")
finally:
    server.shutdown()
    server.server_close()

# ---------------------------------------------------------------------------
print("== 3. kelas sebagai objek amanah ==")
kode, keluar, galat = jalankan(program_kelas([
    'd = Dompet("Miftah", 100)',
    'ucap(d.pemilik)',
    'ucap(d.saldo)',
    'ucap(d.setor(50))',
    'd.saldo = 200',
    'ucap(d.ringkas())',
    'ucap(d)',
]))
cek("instansiasi posisional, baca/tulis medan, metode memakai medan",
    kode == 0 and keluar.splitlines()[:5] == [
        "Miftah", "100", "150", "Miftah: 200",
        "Dompet(pemilik=Miftah, saldo=200)"],
    keluar + galat)

for nama, sumber in [
        ("medan amanah tidak bisa ditulis ulang",
         program_kelas(['d = Dompet("Miftah", 100)',
                        'd.pemilik = "orang lain"'])),
        ("jumlah argumen medan salah ditolak",
         program_kelas(['d = Dompet("Miftah")'])),
        ("medan tidak dikenal ditolak (baca)",
         program_kelas(['d = Dompet("Miftah", 100)',
                        'ucap(d.alamat)'])),
        ("medan tidak dikenal ditolak (tulis)",
         program_kelas(['d = Dompet("Miftah", 100)',
                        'd.alamat = "di sini"'])),
        ("metode menulis medan amanah ditolak",
         'bismillah\nniat: "uji"\nsurah Uji:\n'
         '    kelas A:\n'
         '        amanah medan x\n'
         '        ayat ubah(self, v):\n'
         '            self.x = v\n'
         '    ayat utama:\n'
         '        a = A(1)\n'
         '        a.ubah(2)\n'),
        ("medan ganda di kelas ditolak",
         'bismillah\nniat: "uji"\nsurah Uji:\n'
         '    kelas A:\n'
         '        medan x\n'
         '        medan x\n'
         '    ayat utama:\n'
         '        ucap("tidak sampai sini")\n'),
        ("metode tanpa self ditolak",
         'bismillah\nniat: "uji"\nsurah Uji:\n'
         '    kelas A:\n'
         '        medan x\n'
         '        ayat halo:\n'
         '            kembali "halo"\n'
         '    ayat utama:\n'
         '        ucap("tidak sampai sini")\n'),
        ("medan haram menular: ucap medan ditolak",
         program_kelas(['d = Dompet(haram("Miftah"), 100)',
                        'ucap(d.pemilik)'])),
        ("objek bermedan haram: ucap objek ditolak",
         program_kelas(['d = Dompet(haram("Miftah"), 100)',
                        'ucap(d)'])),
]:
    kode, keluar, galat = jalankan(sumber)
    cek(nama, kode != 0, f"exit={kode} keluar={keluar!r} "
                         f"galat={galat!r}")

kode, keluar, galat = jalankan(
    'bismillah\nniat: "uji"\nsurah Uji:\n'
    '    kelas Kotak:\n'
    '        amanah medan isi\n'
    '    ayat utama:\n'
    '        k = Kotak([1, 2])\n'
    '        b = k.isi\n'
    '        b[0] = 99\n')
cek("medan amanah daftar beku mendalam lewat alias",
    kode != 0 and "amanah" in galat, keluar + galat)

kode, keluar, galat = jalankan(program_kelas([
    'd = Dompet("Miftah", 100)',
    'setor = d.setor',
    'ucap(setor(25))',
    'K = Dompet',
    'e = K("Fatimah", 7)',
    'ucap(e.ringkas())',
]))
cek("metode terikat sebagai nilai + alias kelas bisa instansiasi",
    kode == 0 and "125" in keluar and "Fatimah: 7" in keluar,
    keluar + galat)

kode, keluar, galat = jalankan(program_kelas([
    'asal = Dompet("Miftah", 100)',
    'amanah titipan = asal',
    'asal.saldo = 999',
    'ucap(titipan.saldo)',
    'ucap(asal.saldo)',
]))
cek("amanah objek: salinan beku, aslinya tetap bisa diubah",
    kode == 0 and keluar.splitlines()[:2] == ["100", "999"],
    keluar + galat)

kode, keluar, galat = jalankan(program_kelas([
    'amanah titipan = Dompet("Miftah", 100)',
    'titipan.saldo = 999',
]))
cek("menulis medan objek amanah ditolak",
    kode != 0 and "amanah" in galat, keluar + galat)

kode, keluar, galat = jalankan(
    'bismillah\nniat: "uji"\nsurah Uji:\n'
    '    ayat buat_pengali(faktor):\n'
    '        kelas Pengali:\n'
    '            medan nilai\n'
    '            ayat hasil(self):\n'
    '                kembali self.nilai * faktor\n'
    '        kembali Pengali\n'
    '    ayat utama:\n'
    '        P = buat_pengali(10)\n'
    '        ucap(P(4).hasil())\n')
cek("kelas bersarang: metode menangkap lingkungan definisi",
    kode == 0 and "40" in keluar, keluar + galat)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
