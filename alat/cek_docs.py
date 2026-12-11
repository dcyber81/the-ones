#!/usr/bin/env python3
"""Pemeriksa konsistensi dokumentasi THE ONES.

Menjaga README.md, SPEC.md, CHANGELOG.md, dan docs/keterbatasan.md
selaras dengan kode aktual:

  1. Badge versi README == VERSI di theones.py.
  2. Setiap jalur berkas di blok "Struktur repo" README ada di disk.
  3. Tautan Markdown relatif di README/SPEC/keterbatasan menunjuk
     berkas yang ada.
  4. Item roadmap yang tercentang [x] menyebut jalur dalam backtick
     yang benar-benar ada (klaim selesai harus punya wujud).
  5. Setiap kata kunci interpreter (KATA_KUNCI di theones.py)
     terdokumentasi di SPEC.md.
  6. CHANGELOG punya entri versi berjalan atau seksi [Belum rilis];
     docs/keterbatasan.md tetap menyatakan batas bootstrap dan
     disclaimer bukan fatwa / bukan untuk dana nyata.

Keluar 0 bila selaras, 1 dengan daftar ketidakselarasan bila tidak.
Dijalankan di CI (.github/workflows/tes.yml) dan manual:
    python3 alat/cek_docs.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
masalah = []


def lapor(pesan):
    masalah.append(pesan)


def baca(relatif):
    jalur = ROOT / relatif
    if not jalur.is_file():
        lapor(f"berkas hilang: {relatif}")
        return ""
    return jalur.read_text(encoding="utf-8")


readme = baca("README.md")
spec = baca("SPEC.md")
changelog = baca("CHANGELOG.md")
keterbatasan = baca("docs/keterbatasan.md")
theones = baca("theones.py")

# 1. Versi badge README == VERSI interpreter.
m_versi = re.search(r'^VERSI = "([^"]+)"', theones, re.M)
m_badge = re.search(r"badge/versi-([0-9.]+)-", readme)
if not m_versi:
    lapor("VERSI tidak ditemukan di theones.py")
elif not m_badge:
    lapor("badge versi tidak ditemukan di README.md")
elif m_versi.group(1) != m_badge.group(1):
    lapor(f"versi tidak selaras: README badge {m_badge.group(1)} "
          f"!= theones.py VERSI {m_versi.group(1)}")
versi = m_versi.group(1) if m_versi else ""

# 2. Jalur di blok Struktur repo README ada.
m_blok = re.search(r"## Struktur repo\s*```(.*?)```", readme, re.S)
if not m_blok:
    lapor("blok Struktur repo tidak ditemukan di README.md")
else:
    for baris in m_blok.group(1).splitlines():
        token = baris.strip().split()[0] if baris.strip() else ""
        if "/" in token or token.endswith((".py", ".md", ".sh")):
            if not (ROOT / token).exists():
                lapor(f"Struktur repo menyebut jalur tidak ada: {token}")

# 3. Tautan Markdown relatif menunjuk berkas yang ada.
for nama, isi in (("README.md", readme), ("SPEC.md", spec),
                  ("docs/keterbatasan.md", keterbatasan)):
    dasar = (ROOT / nama).parent
    for tujuan in re.findall(r"\]\(([^)]+)\)", isi):
        tujuan = tujuan.split("#")[0].strip()
        if not tujuan or tujuan.startswith(("http://", "https://",
                                            "mailto:")):
            continue
        if not (dasar / tujuan).exists():
            lapor(f"{nama}: tautan ke berkas tidak ada: {tujuan}")

# 4. Roadmap tercentang: jalur backtick harus ada.
m_roadmap = re.search(r"## Roadmap(.*?)(?:\n---|\Z)", readme, re.S)
if not m_roadmap:
    lapor("seksi Roadmap tidak ditemukan di README.md")
else:
    # Gabung baris lanjutan item (indentasi) ke itemnya.
    item = None
    items = []
    for baris in m_roadmap.group(1).splitlines():
        if re.match(r"- \[[x ]\]", baris):
            item = baris
            items.append(item)
        elif item is not None and baris.startswith("      "):
            items[-1] += " " + baris.strip()
    for teks in items:
        if not teks.startswith("- [x]"):
            continue
        for jalur in re.findall(r"`([^`]+)`", teks):
            if "/" in jalur and not jalur.startswith("--"):
                bersih = jalur.rstrip("/")
                if not (ROOT / bersih).exists():
                    lapor(f"roadmap tercentang menyebut jalur tidak "
                          f"ada: {jalur}  ({teks[:60]}...)")

# 5. Kata kunci interpreter terdokumentasi di SPEC.
m_kk = re.search(r"KATA_KUNCI = \{(.*?)\}", theones, re.S)
if not m_kk:
    lapor("KATA_KUNCI tidak ditemukan di theones.py")
else:
    for kata in re.findall(r'"([^"]+)"', m_kk.group(1)):
        if not re.search(rf"\b{re.escape(kata)}\b", spec):
            lapor(f"kata kunci '{kata}' tidak terdokumentasi di SPEC.md")

# 5b. Versi SPEC yang disebut README == judul SPEC.
m_spec_judul = re.search(r"^# .*— v([0-9.]+)", spec, re.M)
m_spec_readme = re.search(r"spesifikasi bahasa v([0-9.]+)", readme)
if m_spec_judul and m_spec_readme and \
        m_spec_judul.group(1) != m_spec_readme.group(1):
    lapor(f"versi SPEC tidak selaras: README v{m_spec_readme.group(1)} "
          f"!= judul SPEC v{m_spec_judul.group(1)}")

# 6. CHANGELOG + disclaimer keterbatasan.
if versi and versi not in changelog and "[Belum rilis]" not in changelog:
    lapor(f"CHANGELOG tidak menyebut versi {versi} maupun [Belum rilis]")
for frasa, label in (("bootstrap", "batas bootstrap"),
                     ("bukan fatwa", "disclaimer bukan fatwa"),
                     ("dana", "batas dana nyata")):
    if frasa not in keterbatasan.lower():
        lapor(f"docs/keterbatasan.md kehilangan {label} ('{frasa}')")

if masalah:
    print(f"cek_docs: {len(masalah)} ketidakselarasan")
    for m in masalah:
        print(f"  - {m}")
    sys.exit(1)
print("cek_docs: README/SPEC/CHANGELOG/keterbatasan selaras dengan kode")
