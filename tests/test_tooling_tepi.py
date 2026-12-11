#!/usr/bin/env python3
"""Tes tepi tooling THE ONES: masukan rusak tidak boleh crash/hang.

Debugger, mode --tafsir, dan server LSP diberi masukan malformed:
berkas hilang/kosong/rusak sintaks, perintah tak dikenal, breakpoint
aneh, bingkai JSON-RPC terpotong/berantakan, request sebelum
initialize, parameter hilang, posisi hover di luar jangkauan.
Semuanya harus gagal anggun: pesan jelas, tanpa traceback Python,
tanpa menggantung.

Jalankan dari root repo:  python3 tests/test_tooling_tepi.py
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
lolos = gagal = 0


def cek(nama, kondisi, detail=""):
    global lolos, gagal
    if kondisi:
        lolos += 1
        print(f"  LOLOS  {nama}")
    else:
        gagal += 1
        print(f"  GAGAL  {nama}  {detail}")


def jalan(perintah, masukan=None, timeout=30):
    env = dict(os.environ)
    with tempfile.TemporaryDirectory() as tmp:
        env["THEONES_HISAB_LOG"] = str(Path(tmp) / "hisab.log")
        try:
            return subprocess.run(perintah, input=masukan,
                                  capture_output=True, text=True,
                                  cwd=ROOT, env=env, timeout=timeout)
        except subprocess.TimeoutExpired:
            return None


def tanpa_traceback(h):
    return h is not None and "Traceback" not in (h.stdout + h.stderr)


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    kosong = tmp / "kosong.ones"
    kosong.write_text("", encoding="utf-8")
    rusak = tmp / "rusak.ones"
    rusak.write_text('bismillah\nniat: "x"\nsurah X:\n'
                     '    ayat utama:\n        ucap(\n',
                     encoding="utf-8")
    sampah = tmp / "sampah.ones"
    sampah.write_bytes(b"\x00\xff\xfe bukan program \x80\x81")

    print("== --tafsir masukan rusak ==")
    for nama, berkas in (("berkas hilang", tmp / "tidak-ada.ones"),
                         ("berkas kosong", kosong),
                         ("sintaks rusak", rusak),
                         ("biner sampah", sampah)):
        h = jalan([sys.executable, "alat/tafsir.py", str(berkas)])
        cek(f"tafsir {nama}: exit bukan-nol, tanpa traceback",
            h is not None and h.returncode != 0 and tanpa_traceback(h),
            f"hasil={h}")

    print("== Debugger masukan rusak ==")
    h = jalan([sys.executable, "alat/debug.py", str(tmp / "tidak-ada.ones")],
              masukan="jalan\n")
    cek("debugger berkas hilang: anggun",
        h is not None and h.returncode != 0 and tanpa_traceback(h))
    h = jalan([sys.executable, "alat/debug.py", str(rusak)],
              masukan="jalan\n")
    cek("debugger sintaks rusak: anggun",
        h is not None and h.returncode != 0 and tanpa_traceback(h))
    h = jalan([sys.executable, "alat/debug.py", "examples/sapa.ones"],
              masukan="perintah-aneh\nb abc\nb -5\nb 99999\nhapus xyz\n"
                      "lihat tidakada\n\n   \njalan\n")
    cek("debugger perintah aneh: sesi tetap hidup, program selesai",
        h is not None and h.returncode == 0
        and "tidak dikenal" in h.stdout
        and "Assalamualaikum, Miftah" in h.stdout
        and tanpa_traceback(h),
        f"stdout={h.stdout[:300] if h else None!r}")
    for nama, perintah in (
            ("debugger biner sampah",
             [sys.executable, "alat/debug.py", str(sampah)]),
            ("analisis biner sampah",
             [sys.executable, "alat/analisis.py", str(sampah)]),
            ("interpreter biner sampah",
             [sys.executable, "theones.py", str(sampah)])):
        h = jalan(perintah, masukan="jalan\n")
        cek(f"{nama}: galat UTF-8 anggun, tanpa traceback",
            h is not None and h.returncode != 0 and tanpa_traceback(h)
            and "UTF-8" in h.stderr)
    h = jalan([sys.executable, "alat/debug.py", "examples/sapa.ones"],
              masukan="bantuan\nkeluar\n")
    cek("debugger bantuan + keluar bersih",
        h is not None and h.returncode == 0 and tanpa_traceback(h))


def lsp_kirim(mentah, timeout=15):
    """Kirim byte mentah ke LSP, tutup stdin, kembalikan hasil."""
    try:
        return subprocess.run([sys.executable, "editor/lsp.py"],
                              input=mentah, capture_output=True,
                              cwd=ROOT, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None


def bingkai(pesan):
    badan = json.dumps(pesan).encode("utf-8")
    return b"Content-Length: %d\r\n\r\n" % len(badan) + badan


print("== LSP masukan rusak ==")
h = lsp_kirim(b"")
cek("LSP stdin langsung EOF: keluar anggun",
    h is not None and b"Traceback" not in h.stderr)
h = lsp_kirim(b"ini bukan bingkai sama sekali\r\n\r\n{}")
cek("LSP sampah tanpa Content-Length: tidak hang/traceback",
    h is not None and b"Traceback" not in h.stderr)
h = lsp_kirim(b"Content-Length: abc\r\n\r\n{}")
cek("LSP Content-Length bukan angka: tidak hang/traceback",
    h is not None and b"Traceback" not in h.stderr)
h = lsp_kirim(b"Content-Length: 999999999\r\n\r\n{}")
cek("LSP Content-Length raksasa lalu EOF: tidak hang/traceback",
    h is not None and b"Traceback" not in h.stderr)
h = lsp_kirim(bingkai({"jsonrpc": "2.0", "id": 1,
                       "method": "textDocument/hover",
                       "params": {"textDocument": {"uri": "file:///x.ones"},
                                  "position": {"line": 9999,
                                               "character": 9999}}})
              + bingkai({"jsonrpc": "2.0", "id": 2, "method": "shutdown"})
              + bingkai({"jsonrpc": "2.0", "method": "exit"}))
cek("LSP hover sebelum initialize + posisi liar: dijawab, keluar 0",
    h is not None and h.returncode == 0 and b"Traceback" not in h.stderr,
    f"rc={h.returncode if h else None} stderr={h.stderr[:200] if h else b''!r}")
h = lsp_kirim(bingkai({"jsonrpc": "2.0", "method": "textDocument/didOpen",
                       "params": {}})
              + bingkai({"jsonrpc": "2.0", "id": 9, "method": "shutdown"})
              + bingkai({"jsonrpc": "2.0", "method": "exit"}))
cek("LSP didOpen tanpa parameter: tidak crash",
    h is not None and b"Traceback" not in h.stderr,
    f"stderr={h.stderr[:200] if h else b''!r}")
h = lsp_kirim(bingkai({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {}})
              + b"Content-Length: 5\r\n\r\n{rusak"
              + bingkai({"jsonrpc": "2.0", "id": 2, "method": "shutdown"})
              + bingkai({"jsonrpc": "2.0", "method": "exit"}))
cek("LSP JSON rusak di tengah sesi: server bertahan",
    h is not None and b"Traceback" not in h.stderr
    and b"capabilities" in h.stdout)

print(f"\nHasil: {lolos} lolos, {gagal} gagal")
sys.exit(1 if gagal else 0)
