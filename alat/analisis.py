#!/usr/bin/env python3
"""Analisis statis THE ONES — periksa berkas .ones TANPA menjalankannya.

Penggunaan:
    python3 alat/analisis.py berkas.ones [berkas2.ones ...]

Kode keluar 1 bila ada temuan, 0 bila semua bersih.

Yang diperiksa:
  - [pembuka]  program tidak dibuka 'bismillah' dan/atau tanpa 'niat:';
  - [amanah]   amanah diubah lagi (penugasan, penugasan indeks,
               deklarasi ulang, atau dipakai sebagai variabel ulangi);
  - [haram]    data haram mengalir ke ucap(), hisab.catat(), atau
               amanah berstatus halal ('amanah x: halal = ...')
               tanpa dibersihkan dulu;
  - [sintaks]  berkas tidak bisa di-parse.

Aliran haram (taint) ditelusuri lewat penugasan dan ekspresi, mengikuti
semantik theones.py:
  - Sumber haram: haram(...), masukan(), baca_berkas(), argumen().
  - tabayyun() TIDAK membersihkan: ia hanya menjawab benar/salah
    (dan jawaban itu sendiri bersih). Data tetap haram sesudahnya.
    Pengecualian yang memang aman: di dalam cabang
    'jika tabayyun(x) maka:' nilai x terbukti halal (kalau haram,
    tabayyun menjawab salah dan cabang itu tidak dijalankan) —
    analisis ini mengenali penjaga itu, termasuk bentuk
    'jika tidak tabayyun(x) maka: ... selain: <x halal di sini>'.
  - Yang membersihkan: taubat() HANYA sesudah tabayyun(x, pemeriksa)
    pada variabel yang sama. taubat() tanpa pemeriksa dan halal()
    (sudah dihapus dari bahasa) dilaporkan sebagai temuan.
  - tawakkal TIDAK menyembunyikan temuan: ucap(haram(...)) di dalam
    tawakkal tetap dilaporkan. Di runtime galatnya memang tertangkap,
    tetapi secara statis itu tetap aliran haram ke ucap() — contohnya
    examples/amanah.ones baris 18, yang sengaja mendemonstrasikan
    penangkapan itu dan karena itu memang dilaporkan di sini.
  - Pemanggilan ayat dianalisis dengan status haram argumennya
    (parameter menerima status argumen pemanggil); ayat yang tidak
    pernah dipanggil tetap diperiksa sekali dengan parameter halal.
    Nilai kembali ayat berstatus haram bila ada 'kembali' berstatus
    haram. Ayat dari impor tidak dianalisis (berkas lain tidak dibuka);
    hasilnya dianggap haram bila ada argumennya yang haram.

Batasan yang disadari: analisis ini tidak membuktikan program aman.
Ia tidak menelusuri aliran lewat berkas impor, tidak mengenali penjaga
selain pola tabayyun di atas (mis. keluar lebih awal dengan 'kembali'),
dan memperlakukan isi daftar/kamus sebagai satu kesatuan (satu elemen
haram membuat seluruh wadah haram, sama seperti runtime).
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from theones import GalatTheOnes, Parser, lex  # noqa: E402

SUMBER_HARAM = {"haram", "masukan", "baca_berkas", "argumen"}
PEMBERSIH = {"taubat"}
# Builtin yang hasilnya selalu bersih (boolean/teks tanggal/None),
# apa pun status argumennya — sesuai implementasi theones.py.
HASIL_BERSIH = {
    "tabayyun", "ucap", "mengandung", "ada_kunci", "hari_ini",
}
# Builtin lain (panjang, teks, angka, tambah, potong, pisah, gabung,
# huruf_besar/kecil, rapikan, ganti, kunci, pecahan, pembilang,
# penyebut, desimal, nama_hari, format_tanggal) meneruskan status
# haram argumennya, seperti runtime.


class Temuan:
    __slots__ = ("berkas", "baris", "kode", "pesan")

    def __init__(self, berkas, baris, kode, pesan):
        self.berkas = berkas
        self.baris = baris
        self.kode = kode
        self.pesan = pesan

    def __str__(self):
        letak = f"{self.berkas}:{self.baris}" if self.baris else str(self.berkas)
        return f"{letak}: [{self.kode}] {self.pesan}"


def _baris_bermakna(baris_list):
    """Indeks baris yang bukan kosong/komentar/tafsir."""
    hasil = []
    for i, baris in enumerate(baris_list):
        isi = baris.strip()
        if isi and not isi.startswith("#") and not isi.startswith("tafsir:"):
            hasil.append(i)
    return hasil


def _siapkan_sumber(sumber, berkas, temuan):
    """Periksa pembuka bismillah/niat; kembalikan (sumber_sintesis,
    peta_baris) agar parser tetap bisa menganalisis isi program walau
    pembukanya hilang. peta_baris[i] = nomor baris asli (1-based) untuk
    baris sintesis ke-i (0-based), atau None untuk baris sisipan."""
    baris_list = sumber.splitlines()
    bermakna = _baris_bermakna(baris_list)
    peta = list(range(1, len(baris_list) + 1))

    def isi_di(indeks):
        return baris_list[bermakna[indeks]].strip() if indeks < len(bermakna) else ""

    ada_bismillah = isi_di(0) == "bismillah" or \
        isi_di(0).startswith("bismillah #")
    # niat berada di baris bermakna pertama (tanpa bismillah) atau kedua.
    idx_niat = 1 if ada_bismillah else 0
    cocok_niat = re.match(r"niat\s*:\s*(.*)$", isi_di(idx_niat))
    niat_kosong = bool(cocok_niat) and \
        cocok_niat.group(1).strip().strip("\"'").strip() == ""

    if not ada_bismillah:
        baris = bermakna[0] + 1 if bermakna else 1
        temuan.append(Temuan(
            berkas, baris, "pembuka",
            "program harus dibuka dengan 'bismillah'"))
    if not cocok_niat:
        baris = (bermakna[idx_niat] + 1 if idx_niat < len(bermakna)
                 else (bermakna[-1] + 1 if bermakna else 1))
        temuan.append(Temuan(
            berkas, baris, "pembuka",
            "program tanpa niat tidak boleh berjalan; "
            "tulis: niat: \"tujuan program\""))
    elif niat_kosong:
        temuan.append(Temuan(
            berkas, bermakna[idx_niat] + 1, "pembuka",
            "niat tidak boleh kosong"))

    # Sisipkan pembuka dummy yang hilang supaya isi tetap teranalisis.
    if not ada_bismillah and cocok_niat:
        baris_list = ["bismillah"] + baris_list
        peta = [None] + peta
    elif ada_bismillah and not cocok_niat:
        posisi = bermakna[0] + 1
        baris_list.insert(posisi, 'niat: "(analisis statis)"')
        peta.insert(posisi, None)
    elif not ada_bismillah and not cocok_niat:
        baris_list = ["bismillah", 'niat: "(analisis statis)"'] + baris_list
        peta = [None, None] + peta
    elif niat_kosong:
        baris_list[bermakna[idx_niat]] = 'niat: "(analisis statis)"'
    return "\n".join(baris_list) + "\n", peta


# Anggaran kunjungan node analisis. Tanpa ini, ulangi bersarang
# dianalisis dua putaran per tingkat -> waktu eksponensial
# (2^kedalaman) dan analisis hang pada program yang sah.
BATAS_LANGKAH_ANALISIS = 200_000


class Penganalisis:
    def __init__(self, berkas, peta_baris):
        self._langkah = 0
        self.berkas = berkas
        self.peta = peta_baris
        self.temuan = []
        self._terlihat = set()
        self.ayat = {}            # nama -> (parameter, badan)
        self._ayat_dianalisis = {}      # konteks -> status haram hasil
        self._ayat_berjalan = set()     # penjaga rekursi
        self._kembali = []        # tumpukan daftar status 'kembali'
        self.terverifikasi = set()  # nama lolos tabayyun(x, pemeriksa)

    def lapor(self, baris, kode, pesan):
        asli = self.peta[baris - 1] if 1 <= baris <= len(self.peta) else baris
        kunci = (asli, kode, pesan)
        if kunci not in self._terlihat:
            self._terlihat.add(kunci)
            self.temuan.append(Temuan(self.berkas, asli, kode, pesan))

    # -- program ---------------------------------------------------------
    def analisis_program(self, program):
        _, _, surah_list = program
        for _, _, _, isi in surah_list:
            for pernyataan in isi:
                if pernyataan[0] == "ayat":
                    _, _, nama, parameter, badan = pernyataan
                    self.ayat[nama] = (parameter, badan)
        env, amanah = {}, set()
        for _, _, _, isi in surah_list:
            env, amanah = self.analisis_blok(isi, env, amanah)
        # Ayat 'utama' dipanggil interpreter sesudah tingkat surah.
        if "utama" in self.ayat:
            self.analisis_panggilan_ayat("utama", [], env, amanah)
        # Ayat yang belum pernah dianalisis (tidak dipanggil) tetap
        # diperiksa sekali dengan parameter halal.
        for nama, (parameter, _) in list(self.ayat.items()):
            if not any(k[0] == nama for k in self._ayat_dianalisis):
                self.analisis_panggilan_ayat(
                    nama, [False] * len(parameter), env, amanah)

    # -- blok & pernyataan -------------------------------------------------
    def analisis_blok(self, blok, env, amanah):
        env, amanah = dict(env), set(amanah)
        for pernyataan in blok:
            env, amanah = self.analisis_pernyataan(pernyataan, env, amanah)
        return env, amanah

    @staticmethod
    def _gabung(hasil_list):
        """Gabung lingkungan cabang: haram bila haram di cabang mana pun."""
        env, amanah = {}, set()
        for e, a in hasil_list:
            for nama, haram in e.items():
                env[nama] = env.get(nama, False) or haram
            amanah |= a
        return env, amanah

    def _cek_amanah_diubah(self, nama, baris, amanah, cara):
        if nama in amanah:
            self.lapor(baris, "amanah",
                       f"'{nama}' adalah amanah dan tidak boleh {cara}")

    def _hitung_langkah(self):
        self._langkah += 1
        if self._langkah > BATAS_LANGKAH_ANALISIS:
            raise GalatTheOnes(
                "analisis dihentikan: program terlalu besar/"
                "bersarang untuk dianalisis statis")

    def analisis_pernyataan(self, node, env, amanah):
        self._hitung_langkah()
        jenis, baris = node[0], node[1]

        if jenis == "ayat":
            _, _, nama, parameter, badan = node
            self.ayat.setdefault(nama, (parameter, badan))
            return env, amanah
        if jenis == "impor":
            return env, amanah  # berkas lain tidak dibuka
        if jenis == "tugas":
            _, _, nama, expr = node
            haram = self.taint_expr(expr, env, amanah)
            self._cek_amanah_diubah(nama, baris, amanah, "diubah")
            env = dict(env, **{nama: haram})
            return env, amanah
        if jenis == "tugas_indeks":
            _, _, nama, kunci, expr = node
            haram = self.taint_expr(kunci, env, amanah) or \
                self.taint_expr(expr, env, amanah)
            self._cek_amanah_diubah(nama, baris, amanah, "diubah isinya")
            env = dict(env)
            env[nama] = env.get(nama, False) or haram
            return env, amanah
        if jenis == "amanah":
            _, _, nama, expr, wajib_halal = node
            haram = self.taint_expr(expr, env, amanah)
            if nama in amanah:
                self.lapor(baris, "amanah",
                           f"'{nama}' sudah dideklarasikan sebagai amanah")
            if wajib_halal and haram:
                self.lapor(
                    baris, "haram",
                    f"data haram mengalir ke amanah halal '{nama}' "
                    "tanpa taubat()")
            env = dict(env, **{nama: haram})
            return env, amanah | {nama}
        if jenis == "expr":
            self.taint_expr(node[2], env, amanah)
            return env, amanah
        if jenis == "jika":
            _, _, cabang, selain = node
            hasil = []
            for kondisi, blok in cabang:
                self.taint_expr(kondisi, env, amanah)
                env_cabang = dict(env)
                for nama in self._penjaga_tabayyun(kondisi, benar=True):
                    env_cabang[nama] = False
                hasil.append(self.analisis_blok(blok, env_cabang, amanah))
            if selain is not None:
                env_selain = dict(env)
                # 'selain' dari satu cabang 'jika tidak tabayyun(x)'
                # berarti tabayyun(x) benar: x halal di sana.
                if len(cabang) == 1:
                    for nama in self._penjaga_tabayyun(cabang[0][0],
                                                       benar=False):
                        env_selain[nama] = False
                hasil.append(self.analisis_blok(selain, env_selain, amanah))
            else:
                hasil.append((dict(env), set(amanah)))
            return self._gabung(hasil)
        if jenis in ("ulangi_kali", "ulangi_selama"):
            self.taint_expr(node[2], env, amanah)
            return self._analisis_ulangi(node[3], env, amanah)
        if jenis == "ulangi_dalam":
            _, _, nama, wadah, blok = node
            haram = self.taint_expr(wadah, env, amanah)
            self._cek_amanah_diubah(nama, baris, amanah,
                                    "dipakai sebagai variabel ulangi")
            env_awal = dict(env, **{nama: haram})
            return self._analisis_ulangi(blok, env_awal, amanah)
        if jenis == "kembali":
            haram = self.taint_expr(node[2], env, amanah) \
                if node[2] is not None else False
            if self._kembali:
                self._kembali[-1].append(haram)
            return env, amanah
        if jenis in ("berhenti", "lanjut"):
            return env, amanah
        if jenis == "tawakkal":
            _, _, isi, nama_galat, penangan = node
            # tawakkal menangkap galat di runtime, tetapi aliran haram
            # di dalamnya tetap temuan statis (lihat docstring modul).
            hasil = [self.analisis_blok(isi, env, amanah)]
            if penangan is not None:
                env_galat = dict(env)
                if nama_galat:
                    self._cek_amanah_diubah(
                        nama_galat, baris, amanah, "diisi galat tawakkal")
                    env_galat[nama_galat] = False  # teks galat itu bersih
                hasil.append(self.analisis_blok(penangan, env_galat, amanah))
            return self._gabung(hasil)
        return env, amanah

    def _analisis_ulangi(self, blok, env, amanah):
        # Dua putaran: putaran kedua menangkap taint yang terbawa
        # dari akhir badan ulangi ke awal putaran berikutnya.
        hasil = self.analisis_blok(blok, env, amanah)
        env2, amanah2 = self._gabung([(env, amanah), hasil])
        hasil2 = self.analisis_blok(blok, env2, amanah2)
        return self._gabung([(env, amanah), hasil2])

    def _penjaga_tabayyun(self, kondisi, benar):
        """Nama variabel yang terbukti halal bila kondisi bernilai
        `benar`, khusus pola tabayyun(nama) / tidak tabayyun(nama)
        (boleh digabung dengan 'dan' untuk cabang benar)."""
        if kondisi[0] == "dan" and benar:
            return self._penjaga_tabayyun(kondisi[2], True) | \
                self._penjaga_tabayyun(kondisi[3], True)
        if kondisi[0] == "tidak":
            return self._penjaga_tabayyun(kondisi[2], not benar)
        if kondisi[0] == "panggil" and benar:
            fungsi, argumen = kondisi[2], kondisi[3]
            if fungsi[0] == "nama" and fungsi[2] == "tabayyun" and \
                    len(argumen) == 1 and argumen[0][0] == "nama":
                return {argumen[0][2]}
        return set()

    # -- ekspresi: kembalikan True bila hasilnya haram ----------------------
    def taint_expr(self, node, env, amanah):
        self._hitung_langkah()
        jenis = node[0]
        if jenis in ("angka", "teks", "benar"):
            return False
        if jenis == "nama":
            return env.get(node[2], False)
        if jenis == "daftar":
            return any([self.taint_expr(e, env, amanah) for e in node[2]])
        if jenis == "kamus":
            return any([self.taint_expr(k, env, amanah) or
                        self.taint_expr(v, env, amanah)
                        for k, v in node[2]])
        if jenis == "tidak":
            self.taint_expr(node[2], env, amanah)
            return False
        if jenis == "negatif":
            return self.taint_expr(node[2], env, amanah)
        if jenis in ("dan", "atau", "banding"):
            # Hasilnya boolean bersih di runtime.
            self.taint_expr(node[2] if jenis != "banding" else node[3],
                            env, amanah)
            self.taint_expr(node[3] if jenis != "banding" else node[4],
                            env, amanah)
            return False
        if jenis == "hitung":
            return self.taint_expr(node[3], env, amanah) or \
                self.taint_expr(node[4], env, amanah)
        if jenis == "indeks":
            return self.taint_expr(node[2], env, amanah) or \
                self.taint_expr(node[3], env, amanah)
        if jenis == "atribut":
            return False  # hisab.catat sebagai nilai; dicek saat dipanggil
        if jenis == "panggil":
            return self.taint_panggilan(node, env, amanah)
        return False

    def taint_panggilan(self, node, env, amanah):
        _, baris, fungsi, argumen = node
        status_argumen = [self.taint_expr(a, env, amanah) for a in argumen]

        # hisab.catat(x): x tidak boleh haram.
        if fungsi[0] == "atribut" and fungsi[2][0] == "nama" and \
                fungsi[2][2] == "hisab" and fungsi[3] == "catat":
            if any(status_argumen):
                self.lapor(baris, "haram",
                           "data haram mengalir ke hisab.catat() "
                           "tanpa taubat()")
            return False
        if fungsi[0] != "nama":
            return any(status_argumen)
        nama = fungsi[2]

        if nama == "ucap":
            if any(status_argumen):
                self.lapor(baris, "haram",
                           "data haram mengalir ke ucap() tanpa taubat() "
                           "(tabayyun() saja tidak membersihkan)")
            return False
        if nama in SUMBER_HARAM:
            return True
        if nama == "halal":
            self.lapor(baris, "haram",
                       "halal() sudah dihapus: tidak ada relabel "
                       "satu baris; pakai tabayyun(x, pemeriksa) "
                       "lalu taubat(x)")
            return any(status_argumen)
        if nama == "tabayyun" and len(argumen) == 2 and \
                argumen[0][0] == "nama":
            self.terverifikasi.add(argumen[0][2])
            return False
        if nama in PEMBERSIH:
            if any(status_argumen):
                nama_arg = argumen[0][2] if argumen and \
                    argumen[0][0] == "nama" else None
                if nama_arg not in self.terverifikasi:
                    self.lapor(baris, "haram",
                               "taubat() pada data haram tanpa "
                               "tabayyun(x, pemeriksa) sebelumnya")
            return False
        if nama in HASIL_BERSIH:
            return False
        if nama in self.ayat:
            return self.analisis_panggilan_ayat(
                nama, status_argumen, env, amanah)
        # Builtin penerus status & ayat impor/tidak dikenal:
        # hasilnya haram bila ada argumen yang haram.
        return any(status_argumen)

    def analisis_panggilan_ayat(self, nama, status_argumen, env, amanah):
        parameter, badan = self.ayat[nama]
        status = tuple((status_argumen + [False] * len(parameter))
                       [:len(parameter)])
        konteks = (nama, status,
                   frozenset(n for n, h in env.items() if h),
                   frozenset(amanah))
        if konteks in self._ayat_berjalan:
            return any(status)  # rekursi: jangan berputar selamanya
        if konteks in self._ayat_dianalisis:
            return self._ayat_dianalisis[konteks]
        self._ayat_berjalan.add(konteks)
        env_lokal = dict(env)
        for nama_param, haram in zip(parameter, status):
            env_lokal[nama_param] = haram
        amanah_lokal = set(amanah) - set(parameter)
        self._kembali.append([])
        try:
            self.analisis_blok(badan, env_lokal, amanah_lokal)
        finally:
            kembali = self._kembali.pop()
            self._ayat_berjalan.discard(konteks)
        hasil = any(kembali)
        self._ayat_dianalisis[konteks] = hasil
        return hasil


def analisis_sumber(sumber, berkas="(sumber)"):
    """Analisis satu sumber .ones; kembalikan daftar Temuan."""
    temuan = []
    sintesis, peta = _siapkan_sumber(sumber, berkas, temuan)
    try:
        program = Parser(lex(sintesis)).parse_program()
    except RecursionError:
        temuan.append(Temuan(
            berkas, None, "sintaks",
            "program terlalu dalam bersarang"))
        return temuan
    except GalatTheOnes as galat:
        baris = galat.baris
        if baris and 1 <= baris <= len(peta) and peta[baris - 1]:
            baris = peta[baris - 1]
        temuan.append(Temuan(berkas, baris, "sintaks", galat.pesan))
        return temuan
    penganalisis = Penganalisis(berkas, peta)
    try:
        penganalisis.analisis_program(program)
    except GalatTheOnes as galat:
        # Anggaran analisis terlampaui: laporkan sebagai temuan,
        # bukan hang/traceback.
        temuan.append(Temuan(berkas, galat.baris, "batas",
                             galat.pesan))
    except RecursionError:
        temuan.append(Temuan(
            berkas, None, "batas",
            "program terlalu dalam bersarang untuk dianalisis"))
    temuan.extend(penganalisis.temuan)
    temuan.sort(key=lambda t: (t.baris or 0, t.kode))
    return temuan


def main(argv):
    for aliran in (sys.stdout, sys.stderr):
        try:
            aliran.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass
    args = argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip(), file=sys.stderr if not args else sys.stdout)
        return 2 if not args else 0
    ada_temuan = False
    for nama_berkas in args:
        berkas = Path(nama_berkas)
        try:
            sumber = berkas.read_text(encoding="utf-8")
        except OSError as galat:
            print(f"Galat: tidak bisa membaca {berkas}: {galat.strerror}",
                  file=sys.stderr)
            ada_temuan = True
            continue
        except UnicodeDecodeError:
            print(f"Galat: {berkas} bukan teks UTF-8 yang sah",
                  file=sys.stderr)
            ada_temuan = True
            continue
        temuan = analisis_sumber(sumber, str(berkas))
        if temuan:
            ada_temuan = True
            for t in temuan:
                print(t)
        else:
            print(f"{berkas}: bersih")
    return 1 if ada_temuan else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
