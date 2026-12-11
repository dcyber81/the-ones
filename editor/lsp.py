#!/usr/bin/env python3
"""Server LSP minimal untuk bahasa THE ONES (.ones).

Berjalan lewat stdio dengan JSON-RPC berbingkai header Content-Length
(standar Language Server Protocol), tanpa dependensi di luar pustaka
standar Python:

    python3 editor/lsp.py

Kemampuan:
  - initialize / initialized / shutdown / exit;
  - textDocument/didOpen, didChange (sinkronisasi penuh), didClose
    -> textDocument/publishDiagnostics dari analisis statis
    alat/analisis.py (analisis_sumber): aliran haram, amanah diubah,
    pembuka bismillah/niat hilang, dan galat sintaks;
  - textDocument/hover: penjelasan Markdown (Bahasa Indonesia) untuk
    kata kunci dan fungsi bawaan;
  - textDocument/completion: daftar kata kunci + fungsi bawaan.

Metode yang tidak dikenal dijawab galat -32601 (method not found)
bila berupa request, dan diabaikan bila berupa notification. Pesan
yang tidak bisa di-parse sebagai JSON dijawab -32700 (parse error)
dan server tetap hidup. Program pengguna TIDAK pernah dijalankan:
diagnostik murni dari analisis statis.
"""

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _muat_analisis():
    """Muat alat/analisis.py lewat importlib dari jalur repo.

    analisis.py sendiri menyisipkan root repo ke sys.path untuk
    mengimpor theones, jadi cukup muat berkasnya apa adanya.
    """
    jalur = ROOT / "alat" / "analisis.py"
    spec = importlib.util.spec_from_file_location("theones_analisis", jalur)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


try:
    _analisis = _muat_analisis()
    analisis_sumber = _analisis.analisis_sumber
except Exception as galat:  # server tetap hidup tanpa diagnostik
    print(f"lsp.py: gagal memuat alat/analisis.py: {galat}",
          file=sys.stderr)
    analisis_sumber = None


# ---------------------------------------------------------------------------
# Penjelasan hover + completion (Bahasa Indonesia)
# ---------------------------------------------------------------------------

# kata -> (ringkasan satu baris, penjelasan Markdown)
PENJELASAN = {
    # -- kata kunci inti -------------------------------------------------
    "bismillah": (
        "pembuka wajib program",
        "Setiap program THE ONES dibuka dengan `bismillah` sebagai "
        "baris pertama, diikuti `niat:`. Tanpa pembuka ini program "
        "tidak boleh berjalan."),
    "niat": (
        "tujuan program: niat: \"...\"",
        "`niat: \"tujuan program\"` menyatakan maksud program tepat "
        "sesudah `bismillah`. Niat tidak boleh kosong — program tanpa "
        "niat yang jelas tidak boleh berjalan."),
    "amanah": (
        "nilai titipan yang tidak boleh diubah",
        "`amanah nama = nilai` mendeklarasikan titipan yang tidak "
        "boleh diubah lagi (penugasan ulang, ubah isi, atau jadi "
        "variabel `ulangi` adalah galat). Bentuk "
        "`amanah nama: halal = nilai` juga menuntut nilainya sudah "
        "halal — data haram harus dibersihkan dulu dengan `taubat()`."),
    "tabayyun": (
        "verifikasi data: tabayyun(x[, pemeriksa])",
        "`tabayyun(x)` menjawab `benar` hanya bila `x` halal; "
        "`tabayyun(x, pemeriksa)` menjalankan ayat pemeriksa pada "
        "data (haram maupun halal) dan mencatatnya terverifikasi. "
        "Tabayyun TIDAK membersihkan data — untuk itu pakai "
        "`taubat()` sesudahnya. Di dalam cabang "
        "`jika tabayyun(x) maka:` nilai `x` terbukti halal."),
    "taubat": (
        "bersihkan data haram: taubat(x[, konteks])",
        "`taubat(x)` membersihkan data haram menjadi halal, tetapi "
        "hanya sah sesudah `tabayyun(x, pemeriksa)` pada variabel "
        "yang sama — taubat tanpa verifikasi adalah galat. Konteks "
        "opsional (mis. `\"html\"`) menentukan cara pembersihan. "
        "Tidak ada jalan pintas relabel: `halal()` sudah dihapus."),
    "hisab": (
        "jejak audit: hisab.catat(...) / hisab.verifikasi()",
        "`hisab.catat(catatan)` menulis catatan ke jejak audit "
        "berantai hash (hisab.log); catatannya tidak boleh data "
        "haram. `hisab.verifikasi()` memeriksa keutuhan rantai itu. "
        "Setiap perbuatan tercatat dan bisa dipertanggungjawabkan."),
    "catat": (
        "hisab.catat(catatan): tulis jejak audit",
        "Menulis catatan ke jejak audit `hisab` yang berantai hash. "
        "Catatan harus halal — data haram harus diverifikasi dan "
        "dibersihkan (`tabayyun` + `taubat`) sebelum dicatat."),
    "verifikasi": (
        "hisab.verifikasi(): periksa rantai hisab",
        "Memeriksa keutuhan jejak audit `hisab` (rantai hash di "
        "hisab.log) dan menjawab apakah rantai itu utuh."),
    "tawakkal": (
        "blok percobaan: tawakkal: ... jika_gagal galat: ...",
        "`tawakkal:` menjalankan blok dengan berserah diri: bila "
        "galat terjadi, penangan `jika_gagal galat:` yang berjalan. "
        "Usaha tetap wajib — tawakkal menangkap galat, bukan "
        "menyembunyikan aliran haram dari analisis statis."),
    "jika_gagal": (
        "penangan galat tawakkal",
        "`jika_gagal galat:` adalah penangan untuk blok `tawakkal:` "
        "di atasnya; nama sesudahnya menerima teks galat yang "
        "tertangkap."),
    "jika": (
        "percabangan: jika kondisi maka: ... selain: ...",
        "`jika kondisi maka:` menjalankan bloknya bila kondisi "
        "benar; cabang lain ditulis `selain:`. Pola penjaga "
        "`jika tabayyun(x) maka:` membuktikan `x` halal di dalam "
        "cabangnya."),
    "maka": (
        "penutup kondisi jika",
        "`maka:` menutup kondisi pada `jika ... maka:` dan membuka "
        "blok yang dijalankan bila kondisi benar."),
    "selain": (
        "cabang lain dari jika",
        "`selain:` membuka blok yang dijalankan bila kondisi "
        "`jika` sebelumnya salah."),
    "ulangi": (
        "perulangan: ulangi N kali: / selama / untuk setiap",
        "Bentuknya: `ulangi 3 kali:`, `ulangi selama kondisi:`, "
        "atau `ulangi untuk setiap x dalam daftar:`. Variabel "
        "perulangan tidak boleh nama `amanah`."),
    "kali": (
        "ulangi N kali:",
        "`kali:` menutup jumlah pada `ulangi N kali:`."),
    "selama": (
        "ulangi selama kondisi:",
        "`selama` membuka kondisi pada `ulangi selama kondisi:` — "
        "blok berjalan terus selama kondisi benar."),
    "untuk": (
        "ulangi untuk setiap x dalam ...:",
        "Bagian dari `ulangi untuk setiap x dalam wadah:` — "
        "mengunjungi tiap elemen wadah satu per satu."),
    "setiap": (
        "ulangi untuk setiap x dalam ...:",
        "Bagian dari `ulangi untuk setiap x dalam wadah:`."),
    "dalam": (
        "ulangi untuk setiap x dalam wadah:",
        "`dalam` menyebut wadah yang dikunjungi pada "
        "`ulangi untuk setiap x dalam wadah:`."),
    "ayat": (
        "fungsi: ayat nama(parameter): ...",
        "`ayat nama(parameter):` mendefinisikan fungsi di dalam "
        "`surah`. Ayat bernama `utama` dipanggil otomatis sesudah "
        "tingkat surah selesai. Kembalikan nilai dengan `kembali`."),
    "surah": (
        "modul/bagian program: surah Nama:",
        "`surah Nama:` mengelompokkan ayat-ayat dalam satu bagian "
        "program. Isi surah dijalankan berurutan; sesudahnya ayat "
        "`utama` (bila ada) dipanggil."),
    "kelas": (
        "tipe data: kelas Nama: medan ...",
        "`kelas Nama:` mendefinisikan tipe data dengan `medan` "
        "(field) dan ayat metode. Instans dibuat dengan memanggil "
        "nama kelasnya."),
    "medan": (
        "field kelas: medan nama",
        "`medan nama` mendeklarasikan field di dalam `kelas`."),
    "ucap": (
        "tampilkan nilai: ucap(x)",
        "`ucap(x)` menampilkan nilai ke keluaran. Data haram tidak "
        "boleh diucapkan — verifikasi dengan `tabayyun(x, "
        "pemeriksa)` lalu bersihkan dengan `taubat(x)` dulu."),
    "kembali": (
        "kembalikan nilai dari ayat",
        "`kembali nilai` mengakhiri ayat dan memberikan nilai "
        "kepada pemanggil; `kembali` saja memberikan `kosong`."),
    "berhenti": (
        "keluar dari ulangi",
        "`berhenti` menghentikan perulangan `ulangi` terdekat."),
    "lanjut": (
        "lanjut ke putaran berikutnya",
        "`lanjut` melompat ke putaran `ulangi` berikutnya."),
    "impor": (
        "impor berkas .ones lain",
        "`impor \"jalur/berkas.ones\"` memuat surah/ayat dari berkas "
        "lain. Ayat impor yang menerima data haram dianggap "
        "mengembalikan data haram oleh analisis statis."),
    "tafsir": (
        "komentar penjelas: tafsir: ...",
        "`tafsir:` membuka baris penjelasan untuk pembaca manusia; "
        "tidak dijalankan. Jelaskan maksud, bukan sekadar cara."),
    "benar": ("nilai boolean benar", "Nilai kebenaran `benar`."),
    "salah": ("nilai boolean salah", "Nilai kebenaran `salah`."),
    "kosong": (
        "nilai kosong (tidak ada nilai)",
        "`kosong` adalah ketiadaan nilai, mis. hasil ayat tanpa "
        "`kembali` bernilai."),
    "dan": ("operator logika DAN", "`a dan b` benar bila keduanya benar."),
    "atau": (
        "operator logika ATAU",
        "`a atau b` benar bila salah satu (atau keduanya) benar."),
    "tidak": ("operator negasi", "`tidak a` membalik nilai kebenaran `a`."),
    "halal": (
        "status halal (amanah x: halal = ...)",
        "`halal` menandai status data yang terverifikasi, mis. "
        "`amanah pesan: halal = bersih`. Catatan: `halal()` sebagai "
        "fungsi relabel sudah dihapus — pembersihan hanya lewat "
        "`tabayyun(x, pemeriksa)` lalu `taubat(x)`."),
    "haram": (
        "tandai data belum terverifikasi: haram(x)",
        "`haram(x)` menandai data dari luar sebagai belum "
        "terverifikasi. Data haram tidak boleh mengalir ke `ucap()`, "
        "`hisab.catat()`, atau `amanah ...: halal` sebelum "
        "diverifikasi dan dibersihkan."),
    # -- fungsi bawaan -----------------------------------------------------
    "panjang": ("panjang(x): jumlah elemen/karakter",
                "Mengembalikan panjang teks, daftar, atau kamus."),
    "teks": ("teks(x): ubah jadi teks",
             "Mengubah nilai menjadi teks. Status haram argumen "
             "diteruskan ke hasilnya."),
    "angka": ("angka(x): ubah jadi angka eksak",
              "Mengubah teks/nilai menjadi angka (pecahan eksak "
              "bila perlu)."),
    "masukan": ("masukan(pesan): baca dari pengguna (haram)",
                "Membaca satu baris dari pengguna. Hasilnya selalu "
                "haram — verifikasi sebelum dipakai."),
    "baca_berkas": ("baca_berkas(jalur): isi berkas (haram)",
                    "Membaca isi berkas sebagai teks. Hasilnya "
                    "selalu haram — berkas adalah data dari luar."),
    "tulis_berkas": ("tulis_berkas(jalur, isi): tulis berkas",
                     "Menulis teks ke berkas."),
    "ambil_url": ("ambil_url(url): ambil isi URL (haram)",
                  "Mengambil isi dari URL. Hasilnya data dari luar, "
                  "berstatus haram."),
    "argumen": ("argumen(): argumen baris perintah (haram)",
                "Daftar argumen baris perintah program. Berstatus "
                "haram — berasal dari luar program."),
    "tambah": ("tambah(daftar, elemen): tambahkan elemen",
               "Menambahkan elemen ke akhir daftar."),
    "potong": ("potong(x, mulai, akhir): ambil irisan",
               "Mengambil irisan teks/daftar dari indeks mulai "
               "sampai akhir."),
    "pisah": ("pisah(teks, pemisah): pecah teks jadi daftar",
              "Memecah teks menjadi daftar menurut pemisah."),
    "gabung": ("gabung(daftar, pemisah): satukan jadi teks",
               "Menyatukan daftar teks menjadi satu teks."),
    "huruf_besar": ("huruf_besar(teks)", "Mengubah teks jadi huruf besar."),
    "huruf_kecil": ("huruf_kecil(teks)", "Mengubah teks jadi huruf kecil."),
    "rapikan": ("rapikan(teks): buang spasi tepi",
                "Membuang spasi di awal dan akhir teks."),
    "ganti": ("ganti(teks, lama, baru): ganti potongan teks",
              "Mengganti semua kemunculan potongan lama dengan baru."),
    "mengandung": ("mengandung(wadah, isi): ada di dalamnya?",
                   "Menjawab benar/salah apakah isi ada di dalam "
                   "teks/daftar/kamus. Hasilnya selalu bersih."),
    "ada_kunci": ("ada_kunci(kamus, kunci): kunci ada?",
                  "Menjawab benar/salah apakah kunci ada di kamus. "
                  "Hasilnya selalu bersih."),
    "kunci": ("kunci(kamus): daftar kunci",
              "Mengembalikan daftar kunci kamus."),
    "pecahan": ("pecahan(pembilang, penyebut): bilangan rasional eksak",
                "Membuat pecahan eksak — aritmetika THE ONES eksak "
                "secara bawaan, kira-kira adalah pilihan sadar."),
    "pembilang": ("pembilang(x): pembilang pecahan",
                  "Mengembalikan pembilang dari pecahan/angka."),
    "penyebut": ("penyebut(x): penyebut pecahan",
                 "Mengembalikan penyebut dari pecahan/angka."),
    "desimal": ("desimal(x, tempat): teks desimal",
                "Memformat angka sebagai teks desimal dengan jumlah "
                "tempat tertentu — pilihan sadar untuk tampilan."),
    "hari_ini": ("hari_ini(): tanggal hari ini",
                 "Mengembalikan tanggal hari ini. Hasilnya bersih."),
    "nama_hari": ("nama_hari(tanggal): nama hari",
                  "Mengembalikan nama hari dari tanggal."),
    "format_tanggal": ("format_tanggal(tanggal, pola)",
                       "Memformat tanggal menurut pola."),
}

KATA_KUNCI = [
    "bismillah", "niat", "surah", "ayat", "kelas", "medan", "amanah",
    "jika", "maka", "selain", "ulangi", "kali", "selama", "untuk",
    "setiap", "dalam", "tawakkal", "jika_gagal", "kembali", "berhenti",
    "lanjut", "impor", "tafsir", "benar", "salah", "kosong", "dan",
    "atau", "tidak", "halal",
]

FUNGSI_BAWAAN = [
    "ucap", "tabayyun", "taubat", "haram", "panjang", "teks", "angka",
    "masukan", "baca_berkas", "tulis_berkas", "ambil_url", "argumen",
    "tambah", "potong", "pisah", "gabung", "huruf_besar", "huruf_kecil",
    "rapikan", "ganti", "mengandung", "ada_kunci", "kunci", "pecahan",
    "pembilang", "penyebut", "desimal", "hari_ini", "nama_hari",
    "format_tanggal",
]

# CompletionItemKind: Keyword=14, Function=3, Variable=6
_KIND_KATA_KUNCI = 14
_KIND_FUNGSI = 3
_KIND_VARIABEL = 6


def _item_completion():
    items = []
    for kata in KATA_KUNCI:
        ringkas, jelas = PENJELASAN.get(kata, ("kata kunci THE ONES", ""))
        items.append({
            "label": kata,
            "kind": _KIND_KATA_KUNCI,
            "detail": ringkas,
            "documentation": {"kind": "markdown", "value": jelas},
            "insertText": kata,
        })
    for nama in FUNGSI_BAWAAN:
        ringkas, jelas = PENJELASAN.get(nama, ("fungsi bawaan THE ONES", ""))
        items.append({
            "label": nama,
            "kind": _KIND_FUNGSI,
            "detail": ringkas,
            "documentation": {"kind": "markdown", "value": jelas},
            "insertText": f"{nama}($1)",
            "insertTextFormat": 2,  # Snippet
        })
    # hisab adalah objek bawaan, bukan fungsi: tanpa tanda kurung.
    ringkas, jelas = PENJELASAN["hisab"]
    items.append({
        "label": "hisab",
        "kind": _KIND_VARIABEL,
        "detail": ringkas,
        "documentation": {"kind": "markdown", "value": jelas},
        "insertText": "hisab",
    })
    return items


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

_IDENT_RE = re.compile(r"[A-Za-z_À-￿][A-Za-z0-9_À-￿]*")


class ServerLSP:
    def __init__(self, masuk, keluar):
        self.masuk = masuk      # stream biner (sys.stdin.buffer)
        self.keluar = keluar    # stream biner (sys.stdout.buffer)
        self.dokumen = {}       # uri -> {"text": str, "version": ...}
        self.sudah_shutdown = False
        self.selesai = False
        self.kode_keluar = 0

    # -- bingkai JSON-RPC --------------------------------------------------
    def baca_pesan(self):
        """Baca satu pesan; None bila EOF. Header tak dikenal diabaikan."""
        panjang = None
        while True:
            baris = self.masuk.readline()
            if not baris:
                return None  # EOF
            baris = baris.strip()
            if not baris:
                if panjang is not None:
                    break
                continue  # baris kosong liar antar pesan
            if b":" in baris:
                nama, _, nilai = baris.partition(b":")
                if nama.strip().lower() == b"content-length":
                    try:
                        panjang = int(nilai.strip())
                    except ValueError:
                        panjang = None
        if panjang is None or panjang < 0:
            return None
        badan = b""
        while len(badan) < panjang:
            potong = self.masuk.read(panjang - len(badan))
            if not potong:
                return None
            badan += potong
        return badan

    def kirim(self, pesan):
        badan = json.dumps(pesan, ensure_ascii=False).encode("utf-8")
        self.keluar.write(b"Content-Length: %d\r\n\r\n" % len(badan))
        self.keluar.write(badan)
        self.keluar.flush()

    def jawab(self, id_pesan, hasil):
        self.kirim({"jsonrpc": "2.0", "id": id_pesan, "result": hasil})

    def jawab_galat(self, id_pesan, kode, pesan):
        self.kirim({"jsonrpc": "2.0", "id": id_pesan,
                    "error": {"code": kode, "message": pesan}})

    def notifikasi(self, metode, params):
        self.kirim({"jsonrpc": "2.0", "method": metode, "params": params})

    # -- diagnostik ----------------------------------------------------------
    def terbitkan_diagnostik(self, uri):
        dok = self.dokumen.get(uri)
        if dok is None:
            return
        diagnostik = []
        if analisis_sumber is not None:
            try:
                temuan = analisis_sumber(dok["text"], uri)
            except Exception as galat:  # jangan sampai server mati
                print(f"lsp.py: analisis gagal untuk {uri}: {galat}",
                      file=sys.stderr)
                temuan = []
            baris_list = dok["text"].splitlines()
            for t in temuan:
                baris = max(1, t.baris or 1)
                isi = baris_list[baris - 1] if baris <= len(baris_list) else ""
                diagnostik.append({
                    "range": {
                        "start": {"line": baris - 1, "character": 0},
                        "end": {"line": baris - 1,
                                "character": max(1, len(isi))},
                    },
                    # DiagnosticSeverity: Error=1, Warning=2
                    "severity": 1 if t.kode in ("sintaks", "haram") else 2,
                    "code": t.kode,
                    "source": "theones-analisis",
                    "message": t.pesan,
                })
        params = {"uri": uri, "diagnostics": diagnostik}
        if dok.get("version") is not None:
            params["version"] = dok["version"]
        self.notifikasi("textDocument/publishDiagnostics", params)

    # -- hover -----------------------------------------------------------------
    def hover(self, params):
        dok_uri = (params.get("textDocument") or {}).get("uri")
        posisi = params.get("position") or {}
        dok = self.dokumen.get(dok_uri)
        if dok is None:
            return None
        baris_list = dok["text"].splitlines()
        nomor = posisi.get("line", 0)
        if not (0 <= nomor < len(baris_list)):
            return None
        isi = baris_list[nomor]
        kolom = posisi.get("character", 0)
        for cocok in _IDENT_RE.finditer(isi):
            if cocok.start() <= kolom <= cocok.end():
                kata = cocok.group(0)
                if kata not in PENJELASAN:
                    return None
                ringkas, jelas = PENJELASAN[kata]
                return {
                    "contents": {
                        "kind": "markdown",
                        "value": f"**{kata}** — {ringkas}\n\n{jelas}",
                    },
                    "range": {
                        "start": {"line": nomor,
                                  "character": cocok.start()},
                        "end": {"line": nomor,
                                "character": cocok.end()},
                    },
                }
        return None

    # -- penanganan pesan --------------------------------------------------------
    def tangani(self, pesan):
        if not isinstance(pesan, dict):
            return
        metode = pesan.get("method")
        id_pesan = pesan.get("id")
        params = pesan.get("params") or {}
        if not isinstance(params, dict):
            params = {}

        if metode == "initialize":
            self.jawab(id_pesan, {
                "capabilities": {
                    "textDocumentSync": 1,  # Full
                    "hoverProvider": True,
                    "completionProvider": {
                        "triggerCharacters": ["."],
                        "resolveProvider": False,
                    },
                },
                "serverInfo": {"name": "theones-lsp", "version": "0.1.0"},
            })
        elif metode == "initialized":
            pass
        elif metode == "shutdown":
            self.sudah_shutdown = True
            if id_pesan is not None:
                self.jawab(id_pesan, None)
        elif metode == "exit":
            self.selesai = True
            # LSP: kode keluar 0 hanya bila shutdown diterima dulu.
            self.kode_keluar = 0 if self.sudah_shutdown else 1
        elif metode == "textDocument/didOpen":
            dok = params.get("textDocument") or {}
            uri = dok.get("uri")
            if uri:
                self.dokumen[uri] = {"text": dok.get("text", ""),
                                     "version": dok.get("version")}
                self.terbitkan_diagnostik(uri)
        elif metode == "textDocument/didChange":
            dok = params.get("textDocument") or {}
            uri = dok.get("uri")
            perubahan = params.get("contentChanges") or []
            if uri and perubahan:
                # Sinkronisasi penuh: teks terakhir adalah isi utuh.
                teks = perubahan[-1].get("text")
                if teks is not None:
                    self.dokumen[uri] = {"text": teks,
                                         "version": dok.get("version")}
                    self.terbitkan_diagnostik(uri)
        elif metode == "textDocument/didClose":
            uri = (params.get("textDocument") or {}).get("uri")
            if uri:
                self.dokumen.pop(uri, None)
                self.notifikasi("textDocument/publishDiagnostics",
                                {"uri": uri, "diagnostics": []})
        elif metode == "textDocument/hover":
            self.jawab(id_pesan, self.hover(params))
        elif metode == "textDocument/completion":
            self.jawab(id_pesan, _item_completion())
        elif metode in ("$/cancelRequest", "workspace/didChangeConfiguration",
                        "workspace/didChangeWatchedFiles",
                        "textDocument/didSave"):
            pass  # notification yang dikenal tetapi tidak perlu tindakan
        elif id_pesan is not None:
            self.jawab_galat(id_pesan, -32601,
                             f"Metode tidak dikenal: {metode}")
        # notification tak dikenal: abaikan diam-diam

    def jalankan(self):
        while not self.selesai:
            badan = self.baca_pesan()
            if badan is None:
                break
            try:
                pesan = json.loads(badan.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                self.jawab_galat(None, -32700, "Parse error")
                continue
            try:
                self.tangani(pesan)
            except Exception as galat:  # satu pesan rusak jangan bunuh server
                print(f"lsp.py: galat menangani pesan: {galat}",
                      file=sys.stderr)
                if isinstance(pesan, dict) and pesan.get("id") is not None:
                    self.jawab_galat(pesan["id"], -32603,
                                     f"Galat internal: {galat}")
        return self.kode_keluar


def main():
    server = ServerLSP(sys.stdin.buffer, sys.stdout.buffer)
    return server.jalankan()


if __name__ == "__main__":
    sys.exit(main())
