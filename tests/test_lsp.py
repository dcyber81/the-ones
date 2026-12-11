#!/usr/bin/env python3
"""Tes server LSP THE ONES (editor/lsp.py) lewat stdio JSON-RPC.

Jalankan dari root repo:  python3 tests/test_lsp.py

Menjalankan server sebagai subprocess, mengirim initialize,
didOpen (program beraliran haram, program bersih, program rusak
sintaks), didChange, hover, completion, metode tak dikenal, JSON
rusak, didClose, lalu shutdown/exit — dan memeriksa jawaban serta
diagnostiknya. Program uji tidak pernah dieksekusi server (murni
analisis statis), jadi tidak ada hisab.log yang tersentuh.
"""

import json
import os
import select
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "editor" / "lsp.py"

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


class Klien:
    """Klien JSON-RPC minimal berbingkai Content-Length."""

    def __init__(self, proses):
        self.proses = proses
        self.penyangga = b""
        self.antrean = []  # pesan yang sudah terbaca tapi belum dipakai
        self.id_berikut = 1

    def kirim(self, pesan):
        badan = json.dumps(pesan).encode("utf-8")
        self.proses.stdin.write(
            b"Content-Length: %d\r\n\r\n" % len(badan) + badan)
        self.proses.stdin.flush()

    def kirim_mentah(self, badan):
        self.proses.stdin.write(
            b"Content-Length: %d\r\n\r\n" % len(badan) + badan)
        self.proses.stdin.flush()

    def minta(self, metode, params=None):
        id_pesan = self.id_berikut
        self.id_berikut += 1
        self.kirim({"jsonrpc": "2.0", "id": id_pesan,
                    "method": metode, "params": params or {}})
        return self.tunggu(lambda p: p.get("id") == id_pesan)

    def beri_tahu(self, metode, params=None):
        self.kirim({"jsonrpc": "2.0", "method": metode,
                    "params": params or {}})

    def _baca_satu(self, batas_detik=10):
        """Baca satu pesan dari server; None bila timeout/EOF."""
        while True:
            akhir = self.penyangga.find(b"\r\n\r\n")
            if akhir != -1:
                header = self.penyangga[:akhir].decode("ascii", "replace")
                panjang = None
                for baris in header.split("\r\n"):
                    if baris.lower().startswith("content-length:"):
                        panjang = int(baris.split(":", 1)[1].strip())
                awal = akhir + 4
                if panjang is not None and \
                        len(self.penyangga) >= awal + panjang:
                    badan = self.penyangga[awal:awal + panjang]
                    self.penyangga = self.penyangga[awal + panjang:]
                    return json.loads(badan.decode("utf-8"))
            siap, _, _ = select.select(
                [self.proses.stdout], [], [], batas_detik)
            if not siap:
                return None
            potong = os.read(self.proses.stdout.fileno(), 65536)
            if not potong:
                return None
            self.penyangga += potong

    def tunggu(self, cocok):
        """Tunggu pesan yang memenuhi predikat; simpan sisanya."""
        for i, pesan in enumerate(self.antrean):
            if cocok(pesan):
                return self.antrean.pop(i)
        while True:
            pesan = self._baca_satu()
            if pesan is None:
                return None
            if cocok(pesan):
                return pesan
            self.antrean.append(pesan)

    def tunggu_diagnostik(self, uri):
        pesan = self.tunggu(
            lambda p: p.get("method") ==
            "textDocument/publishDiagnostics" and
            (p.get("params") or {}).get("uri") == uri)
        return None if pesan is None else pesan["params"]["diagnostics"]


PROGRAM_HARAM = (
    'bismillah\n'
    'niat: "uji aliran haram"\n'
    'surah Uji:\n'
    '    ayat utama:\n'
    '        ucap(haram("data kotor"))\n'
)
PROGRAM_BERSIH = (
    'bismillah\n'
    'niat: "uji program bersih"\n'
    'surah Uji:\n'
    '    ayat utama:\n'
    '        amanah pesan: halal = "halo dunia"\n'
    '        ucap(pesan)\n'
)
PROGRAM_RUSAK = (
    'bismillah\n'
    'niat: "uji sintaks rusak"\n'
    'surah Uji:\n'
    '    ayat utama:\n'
    '        ucap(\n'
)


def buka(klien, uri, teks):
    klien.beri_tahu("textDocument/didOpen", {
        "textDocument": {"uri": uri, "languageId": "theones",
                         "version": 1, "text": teks}})


def main():
    env = dict(os.environ)
    # Pertahanan saja: server tidak mengeksekusi program, tetapi bila
    # suatu saat ia menyentuh hisab, arahkan ke berkas sementara.
    env["THEONES_HISAB_LOG"] = os.path.join(
        tempfile.gettempdir(), "theones-test-lsp-hisab.log")
    proses = subprocess.Popen(
        [sys.executable, str(SERVER)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=env)
    klien = Klien(proses)
    try:
        # -- initialize -------------------------------------------------
        jawaban = klien.minta("initialize", {
            "processId": os.getpid(), "rootUri": ROOT.as_uri(),
            "capabilities": {}})
        hasil = (jawaban or {}).get("result") or {}
        kemampuan = hasil.get("capabilities") or {}
        cek("initialize: textDocumentSync penuh (1)",
            kemampuan.get("textDocumentSync") == 1, str(kemampuan))
        cek("initialize: hoverProvider + completionProvider",
            kemampuan.get("hoverProvider") is True and
            bool(kemampuan.get("completionProvider")), str(kemampuan))
        klien.beri_tahu("initialized", {})

        # -- diagnostik: aliran haram -----------------------------------
        uri_haram = "file:///uji-haram.ones"
        buka(klien, uri_haram, PROGRAM_HARAM)
        diagnostik = klien.tunggu_diagnostik(uri_haram)
        cek("didOpen haram: diagnostik terbit",
            bool(diagnostik), str(diagnostik))
        temuan_haram = [d for d in (diagnostik or [])
                        if d.get("code") == "haram"]
        cek("didOpen haram: kode 'haram' di baris ucap (0-based 4)",
            len(temuan_haram) == 1 and
            temuan_haram[0]["range"]["start"]["line"] == 4 and
            "ucap" in temuan_haram[0]["message"], str(diagnostik))
        cek("didOpen haram: severity Error + source analisis",
            bool(temuan_haram) and
            temuan_haram[0].get("severity") == 1 and
            temuan_haram[0].get("source") == "theones-analisis",
            str(diagnostik))

        # -- diagnostik: program bersih ----------------------------------
        uri_bersih = "file:///uji-bersih.ones"
        buka(klien, uri_bersih, PROGRAM_BERSIH)
        diagnostik = klien.tunggu_diagnostik(uri_bersih)
        cek("didOpen bersih: tanpa diagnostik",
            diagnostik == [], str(diagnostik))

        # -- diagnostik: sintaks rusak ------------------------------------
        uri_rusak = "file:///uji-rusak.ones"
        buka(klien, uri_rusak, PROGRAM_RUSAK)
        diagnostik = klien.tunggu_diagnostik(uri_rusak)
        cek("didOpen rusak: diagnostik kode 'sintaks'",
            bool(diagnostik) and
            any(d.get("code") == "sintaks" for d in diagnostik),
            str(diagnostik))

        # -- didChange: haram diperbaiki jadi bersih ----------------------
        klien.beri_tahu("textDocument/didChange", {
            "textDocument": {"uri": uri_haram, "version": 2},
            "contentChanges": [{"text": PROGRAM_BERSIH}]})
        diagnostik = klien.tunggu_diagnostik(uri_haram)
        cek("didChange ke program bersih: diagnostik kosong",
            diagnostik == [], str(diagnostik))

        # -- hover ---------------------------------------------------------
        # PROGRAM_BERSIH baris 4 (0-based): "        amanah pesan: ..."
        jawaban = klien.minta("textDocument/hover", {
            "textDocument": {"uri": uri_bersih},
            "position": {"line": 4, "character": 10}})
        isi = (((jawaban or {}).get("result") or {})
               .get("contents") or {}).get("value", "")
        cek("hover 'amanah': penjelasan Markdown Bahasa Indonesia",
            "amanah" in isi and "titipan" in isi, isi[:200])
        # baris 5: "        ucap(pesan)"
        jawaban = klien.minta("textDocument/hover", {
            "textDocument": {"uri": uri_bersih},
            "position": {"line": 5, "character": 10}})
        isi = (((jawaban or {}).get("result") or {})
               .get("contents") or {}).get("value", "")
        cek("hover 'ucap': penjelasan fungsi bawaan",
            "ucap" in isi and "haram" in isi, isi[:200])
        # kata bukan kata kunci: "pesan" pada baris 5 kolom 14
        jawaban = klien.minta("textDocument/hover", {
            "textDocument": {"uri": uri_bersih},
            "position": {"line": 5, "character": 14}})
        cek("hover kata biasa: hasil null",
            jawaban is not None and jawaban.get("result") is None,
            str(jawaban))

        # -- completion ------------------------------------------------------
        jawaban = klien.minta("textDocument/completion", {
            "textDocument": {"uri": uri_bersih},
            "position": {"line": 5, "character": 8}})
        items = (jawaban or {}).get("result") or []
        if isinstance(items, dict):
            items = items.get("items") or []
        label = {item.get("label") for item in items}
        cek("completion: kata kunci inti ada",
            {"bismillah", "niat", "amanah", "tawakkal", "jika",
             "ulangi", "ayat", "surah", "kelas"} <= label, str(label))
        cek("completion: fungsi bawaan + hisab ada",
            {"ucap", "tabayyun", "taubat", "hisab"} <= label, str(label))
        item_ucap = next((i for i in items if i.get("label") == "ucap"),
                         {})
        cek("completion: ucap berjenis Function (3) + detail Indonesia",
            item_ucap.get("kind") == 3 and bool(item_ucap.get("detail")),
            str(item_ucap))

        # -- ketahanan: metode tak dikenal + JSON rusak ----------------------
        jawaban = klien.minta("metode/tidakAda", {})
        cek("request tak dikenal: galat -32601",
            bool(jawaban) and
            (jawaban.get("error") or {}).get("code") == -32601,
            str(jawaban))
        klien.beri_tahu("notifikasi/tidakAda", {})
        klien.kirim_mentah(b"{ini bukan json")
        jawaban = klien.tunggu(
            lambda p: (p.get("error") or {}).get("code") == -32700)
        cek("JSON rusak: galat parse -32700, server tetap hidup",
            jawaban is not None, str(jawaban))
        jawaban = klien.minta("textDocument/completion", {
            "textDocument": {"uri": uri_bersih},
            "position": {"line": 0, "character": 0}})
        cek("server masih menjawab sesudah galat",
            bool((jawaban or {}).get("result")), str(jawaban)[:200])

        # -- didClose membersihkan diagnostik --------------------------------
        klien.beri_tahu("textDocument/didClose",
                        {"textDocument": {"uri": uri_rusak}})
        diagnostik = klien.tunggu_diagnostik(uri_rusak)
        cek("didClose: diagnostik dikosongkan",
            diagnostik == [], str(diagnostik))

        # -- shutdown / exit ---------------------------------------------------
        jawaban = klien.minta("shutdown")
        cek("shutdown: hasil null",
            jawaban is not None and jawaban.get("result") is None,
            str(jawaban))
        klien.beri_tahu("exit")
        try:
            kode = proses.wait(timeout=10)
        except subprocess.TimeoutExpired:
            kode = None
            proses.kill()
        cek("exit sesudah shutdown: proses keluar kode 0",
            kode == 0, f"kode={kode}")
    finally:
        if proses.poll() is None:
            proses.kill()
            proses.wait(timeout=5)

    print(f"\n{lolos} LOLOS, {gagal} GAGAL")
    return 1 if gagal else 0


if __name__ == "__main__":
    sys.exit(main())
