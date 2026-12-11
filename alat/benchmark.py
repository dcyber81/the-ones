#!/usr/bin/env python3
"""Benchmark performa THE ONES — angka terukur, bukan klaim.

Mengukur program yang sama (`alat/bench/*.ones`, ditambah
`examples/sapa.ones` sebagai garis dasar biaya startup) lewat empat
jalur eksekusi:

  - bootstrap : python3 theones.py program.ones
  - selfhost  : python3 theones.py selfhost/theones.ones program.ones
  - vm        : sistem/vm-standalone/theones-vm program.ones
                (kompilasi .ones -> bytecode termasuk di tiap jalan,
                karena itulah yang dialami pemakai jalur ini)
  - ke-c      : sistem/ke-c/kompilasi.py --bangun sekali (waktu
                kompilasi dilaporkan terpisah, tidak masuk median
                jalan), lalu biner native-nya yang diukur

Yang diukur adalah waktu dinding (wall-clock) proses utuh: startup
interpreter/biner, baca+lex+parse (atau kompilasi, untuk VM),
eksekusi, cetak keluaran, dan satu entri `hisab.catat` di akhir
program — persis yang dialami pemakai dari shell. Ini bukan
micro-benchmark eksekusi murni; biaya startup sengaja tidak
disembunyikan, dan baris `sapa` menunjukkan besarnya.

Kejujuran pengukuran:

  - Program di luar subset suatu jalur dilaporkan sebagai
    "tidak bisa" beserta galatnya, bukan dilewati diam-diam.
    (Keempat program di sini saat ini jalan di keempat jalur;
    mekanisme "tidak bisa" tetap ada untuk program berikutnya.)
  - Keluaran baris pertama tiap jalur wajib sama dengan acuan
    bootstrap; beda = ditandai GAGAL, bukan dirata-rata.
  - `THEONES_HISAB_LOG` diarahkan ke berkas sementara dan log-nya
    dikosongkan sebelum tiap jalan, supaya rantai hisab yang makin
    panjang tidak menggeser angka dan repo tidak kotor. Penulisan
    satu entri hisab (termasuk HMAC di bootstrap) tetap terukur.
  - Jalur program diberikan relatif terhadap root repo dengan cwd
    root: self-host membaca target lewat sandbox `baca_berkas` dan
    VM menerima argumen sebagai data haram, jadi jalur absolut di
    luar pohon repo memang ditolak (lihat tests/test_konformansi.py).
  - Median dari `--ulang` jalan (bawaan 3), plus min–maks. Mesin
    bersama/berisik membuat angka mutlak tidak bisa dibandingkan
    antar-mesin; rasio antarjalur pada mesin yang sama lebih
    bermakna, itu pun hanya untuk program sekecil ini.

Pakai:
    python3 alat/benchmark.py [--ulang N] [--timeout DETIK]
                              [--program fib,jumlah-loop]
                              [--jalur bootstrap,vm]

Hasil pengukuran yang diterbitkan ada di docs/performa.md beserta
catatan mesinnya; jalankan ulang alat ini untuk memperbaruinya.
"""

import argparse
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (nama, berkas relatif root, keterangan beban)
PROGRAM = [
    ("sapa (startup)", "examples/sapa.ones",
     "program terkecil: biaya startup + satu hisab"),
    ("fib", "alat/bench/fib.ones",
     "fib(17) rekursif, 5.167 panggilan ayat"),
    ("jumlah-loop", "alat/bench/jumlah-loop.ones",
     "ulangi selama: jumlah 1..5.000"),
    ("waris-aritmetika", "alat/bench/waris-aritmetika.ones",
     "2.000x pembagian waris pecahan eksak 1/8 + 1/6 + sisa"),
]

# Baris keluaran pertama yang benar, dihitung tangan — acuan silang
# supaya bootstrap yang salah pun ketahuan, bukan jadi kebenaran.
HARAPAN = {
    "sapa (startup)": "Assalamualaikum, Miftah",
    "fib": "1597",
    "jumlah-loop": "12502500",
    "waris-aritmetika": "240000000000",
}

JALUR = ["bootstrap", "selfhost", "vm", "ke-c"]


def perintah(jalur, berkas, biner=None):
    if jalur == "bootstrap":
        return [sys.executable, "theones.py", berkas]
    if jalur == "selfhost":
        return [sys.executable, "theones.py",
                "selfhost/theones.ones", berkas]
    if jalur == "vm":
        return ["sistem/vm-standalone/theones-vm", berkas]
    if jalur == "ke-c":
        return [str(biner)]
    raise ValueError(jalur)


def jalankan_sekali(perintah_list, env, log_hisab, timeout):
    """Satu jalan terukur. Kembalikan (detik, kode, baris_pertama,
    galat). Log hisab dikosongkan dulu (kunci HMAC dibiarkan)."""
    try:
        log_hisab.unlink()
    except FileNotFoundError:
        pass
    mulai = time.perf_counter()
    try:
        hasil = subprocess.run(perintah_list, cwd=ROOT, env=env,
                               capture_output=True, text=True,
                               timeout=timeout)
    except subprocess.TimeoutExpired:
        return time.perf_counter() - mulai, None, "", \
            f"timeout >{timeout} detik"
    detik = time.perf_counter() - mulai
    # VM mencetak banner "Niat program: ..." lebih dulu; baris
    # keluaran program adalah baris pertama sesudahnya (sama seperti
    # normalisasi tests/test_konformansi.py).
    baris = [b for b in hasil.stdout.splitlines()
             if not b.startswith("Niat program:")]
    galat = (hasil.stderr or hasil.stdout).strip().splitlines()
    return detik, hasil.returncode, (baris[0] if baris else ""), \
        (galat[0] if galat else "")


def ukur(jalur, nama, berkas, env, log_hisab, ulang, timeout, tmp):
    """Kembalikan dict hasil satu sel tabel."""
    biner = None
    detik_kompilasi = None
    if jalur == "ke-c":
        if not shutil.which("cc"):
            return {"status": "tidak bisa", "alasan": "cc tidak ada"}
        biner = Path(tmp) / ("native-" + nama.replace(" ", "-")
                             .replace("(", "").replace(")", ""))
        mulai = time.perf_counter()
        kompilasi = subprocess.run(
            [sys.executable, "sistem/ke-c/kompilasi.py", berkas,
             "-o", str(biner) + ".c", "--bangun", str(biner)],
            cwd=ROOT, env=env, capture_output=True, text=True,
            timeout=timeout)
        detik_kompilasi = time.perf_counter() - mulai
        if kompilasi.returncode != 0:
            alasan = (kompilasi.stderr or kompilasi.stdout) \
                .strip().splitlines()
            return {"status": "tidak bisa",
                    "alasan": alasan[0] if alasan else "kompilasi gagal",
                    "kompilasi": detik_kompilasi}
    waktu = []
    for _ in range(ulang):
        detik, kode, baris_pertama, galat = jalankan_sekali(
            perintah(jalur, berkas, biner), env, log_hisab, timeout)
        if kode != 0:
            return {"status": "gagal",
                    "alasan": galat or f"exit {kode}",
                    "kompilasi": detik_kompilasi}
        if baris_pertama != HARAPAN[nama]:
            return {"status": "gagal",
                    "alasan": f"keluaran {baris_pertama!r} != "
                              f"harapan {HARAPAN[nama]!r}",
                    "kompilasi": detik_kompilasi}
        waktu.append(detik)
    return {"status": "ok", "median": statistics.median(waktu),
            "min": min(waktu), "maks": max(waktu), "waktu": waktu,
            "kompilasi": detik_kompilasi}


def info_mesin():
    cpu = platform.processor() or platform.machine()
    try:
        for baris in Path("/proc/cpuinfo").read_text().splitlines():
            if baris.startswith("model name"):
                cpu = baris.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    cc = "tidak ada"
    if shutil.which("cc"):
        cc = subprocess.run(["cc", "--version"], capture_output=True,
                            text=True).stdout.splitlines()[0]
    return [
        f"- Mesin: {platform.system()} {platform.machine()}, "
        f"CPU {cpu}, {os.cpu_count()} CPU terlihat",
        f"- Python: {platform.python_version()} "
        f"({sys.executable})",
        f"- cc: {cc}",
        f"- Tanggal ukur: {time.strftime('%Y-%m-%d %H:%M %Z')}",
    ]


def format_detik(detik):
    if detik < 0.01:
        return f"{detik * 1000:.1f} ms"
    if detik < 1:
        return f"{detik * 1000:.0f} ms"
    return f"{detik:.2f} dtk"


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark empat jalur eksekusi THE ONES")
    parser.add_argument("--ulang", type=int, default=3,
                        help="jalan per sel, diambil mediannya "
                             "(bawaan 3)")
    parser.add_argument("--timeout", type=float, default=300,
                        help="batas detik per jalan (bawaan 300)")
    parser.add_argument("--program", default="",
                        help="daftar nama program dipisah koma")
    parser.add_argument("--jalur", default="",
                        help="daftar jalur dipisah koma: "
                             + ",".join(JALUR))
    args = parser.parse_args()

    program = PROGRAM
    if args.program:
        dipilih = {p.strip() for p in args.program.split(",")}
        program = [p for p in PROGRAM
                   if p[0] in dipilih
                   or p[0].split(" ")[0] in dipilih]
    jalur_list = JALUR
    if args.jalur:
        jalur_list = [j.strip() for j in args.jalur.split(",")
                      if j.strip() in JALUR]

    hasil = {}
    with tempfile.TemporaryDirectory(prefix="theones-bench-") as tmp:
        log_hisab = Path(tmp) / "hisab.log"
        env = dict(os.environ)
        env["THEONES_HISAB_LOG"] = str(log_hisab)
        for nama, berkas, _ in program:
            for jalur in jalur_list:
                print(f"mengukur {nama} lewat {jalur} ...",
                      file=sys.stderr, flush=True)
                hasil[(nama, jalur)] = ukur(
                    jalur, nama, berkas, env, log_hisab,
                    args.ulang, args.timeout, tmp)

    print("## Mesin dan cara ukur")
    print()
    for baris in info_mesin():
        print(baris)
    print(f"- Ulang per sel: {args.ulang}x, angka tabel = median "
          f"waktu dinding proses utuh (startup + eksekusi + "
          f"satu hisab.catat)")
    print()
    print("| Program | Beban | " + " | ".join(jalur_list) + " |")
    print("|---|---|" + "---|" * len(jalur_list))
    for nama, berkas, beban in program:
        sel = []
        for jalur in jalur_list:
            h = hasil[(nama, jalur)]
            if h["status"] == "ok":
                teks = format_detik(h["median"])
                if args.ulang > 1:
                    teks += (f" ({format_detik(h['min'])}–"
                             f"{format_detik(h['maks'])})")
                sel.append(teks)
            else:
                sel.append(f"{h['status']}")
        print(f"| `{berkas}` | {beban} | " + " | ".join(sel) + " |")
    print()
    # Rasio terhadap bootstrap, hanya untuk sel yang sama-sama ok.
    if "bootstrap" in jalur_list and len(jalur_list) > 1:
        print("Rasio median terhadap bootstrap (program sama):")
        print()
        for nama, _, _ in program:
            acuan = hasil[(nama, "bootstrap")]
            if acuan["status"] != "ok":
                continue
            bagian = []
            for jalur in jalur_list:
                if jalur == "bootstrap":
                    continue
                h = hasil[(nama, jalur)]
                if h["status"] == "ok":
                    bagian.append(
                        f"{jalur} {h['median'] / acuan['median']:.2f}x")
                else:
                    bagian.append(f"{jalur} {h['status']}")
            print(f"- {nama}: " + ", ".join(bagian))
        print()
    for (nama, jalur), h in hasil.items():
        if h["status"] != "ok":
            print(f"- {nama} lewat {jalur}: {h['status']} — "
                  f"{h['alasan']}")
        if h.get("kompilasi") is not None and h["status"] == "ok":
            print(f"- {nama} lewat ke-c: kompilasi sekali "
                  f"{format_detik(h['kompilasi'])} "
                  f"(tidak masuk median jalan)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
