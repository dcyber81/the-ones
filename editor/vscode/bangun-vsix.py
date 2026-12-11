#!/usr/bin/env python3
"""Bangun paket .vsix ekstensi VS Code THE ONES — Python murni, tanpa npm.

Penggunaan:
    python3 editor/vscode/bangun-vsix.py [jalur-keluaran.vsix]

Tanpa argumen, hasilnya editor/vscode/theones-<versi>.vsix (nama &
versi dari package.json). Pasang dengan:

    code --install-extension editor/vscode/theones-<versi>.vsix

Berkas .vsix pada dasarnya arsip ZIP (Open Packaging Conventions)
dengan tiga bagian:

    [Content_Types].xml     peta ekstensi berkas -> tipe konten
    extension.vsixmanifest  manifes paket (identitas, mesin VS Code,
                            aset) — padanan package.json untuk VS Code
    extension/...           isi ekstensi itu sendiri (package.json,
                            extension.js, grammar, README, LICENSE)

Itu format yang sama yang dihasilkan `vsce package`; skrip ini
menulisnya langsung dengan zipfile pustaka standar supaya membangun
.vsix tidak butuh Node/npm. Isi zip deterministik: urutan berkas
tetap dan timestamp dibekukan, jadi dua kali bangun dari sumber yang
sama menghasilkan berkas yang sama persis.

Catatan jujur: .vsix hanya mengemas folder editor/vscode. Server LSP
(editor/lsp.py) tetap di luar paket — ekstensi mencarinya lewat
workspace repo atau pengaturan theones.lsp.serverPath, persis seperti
instalasi manual (lihat README.md di folder ini).
"""

import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

FOLDER = Path(__file__).resolve().parent
# Timestamp beku untuk zip deterministik (epoch ZIP).
WAKTU_BEKU = (1980, 1, 1, 0, 0, 0)

TIPE_KONTEN = {
    "json": "application/json",
    "js": "application/javascript",
    "md": "text/markdown",
    "txt": "text/plain",
    "xml": "text/xml",
    "vsixmanifest": "text/xml",
}


def kumpulkan_berkas():
    """Berkas ekstensi yang masuk paket: {jalur-di-zip: jalur-di-disk}.

    Hanya isi ekstensi yang dikenal yang dikemas — skrip bangun ini
    sendiri, .vsix lama, dan cache tidak ikut.
    """
    berkas = {}
    wajib = ["package.json", "extension.js",
             "language-configuration.json", "README.md"]
    for nama in wajib:
        jalur = FOLDER / nama
        if not jalur.is_file():
            raise SystemExit(f"Galat: berkas wajib hilang: {jalur}")
        berkas[f"extension/{nama}"] = jalur
    for jalur in sorted((FOLDER / "syntaxes").rglob("*")):
        if jalur.is_file():
            relatif = jalur.relative_to(FOLDER).as_posix()
            berkas[f"extension/{relatif}"] = jalur
    # LICENSE repo (package.json: "SEE LICENSE IN ../../LICENSE")
    # ikut sebagai extension/LICENSE.txt, seperti yang dilakukan vsce.
    lisensi = FOLDER.parent.parent / "LICENSE"
    if lisensi.is_file():
        berkas["extension/LICENSE.txt"] = lisensi
    return berkas


def buat_content_types(jalur_zip):
    ekstensi = sorted({Path(j).suffix.lstrip(".").lower()
                       for j in jalur_zip} | {"vsixmanifest"})
    baris = ['<?xml version="1.0" encoding="utf-8"?>',
             '<Types xmlns="http://schemas.openxmlformats.org/'
             'package/2006/content-types">']
    for ext in ekstensi:
        tipe = TIPE_KONTEN.get(ext, "application/octet-stream")
        baris.append(f'  <Default Extension={quoteattr(ext)} '
                     f'ContentType={quoteattr(tipe)}/>')
    baris.append("</Types>")
    return "\n".join(baris) + "\n"


def buat_manifes(paket, ada_lisensi):
    """extension.vsixmanifest dari package.json."""
    nama = paket["name"]
    penerbit = paket["publisher"]
    versi = paket["version"]
    tampil = paket.get("displayName", nama)
    deskripsi = paket.get("description", "")
    mesin = paket.get("engines", {}).get("vscode", "^1.75.0")
    kategori = ",".join(paket.get("categories", []))
    kata_kunci = ",".join(paket.get("keywords", []))
    aset_lisensi = ""
    if ada_lisensi:
        aset_lisensi = (
            '\n    <Asset Type="Microsoft.VisualStudio.Services.'
            'Content.License" Path="extension/LICENSE.txt" '
            'Addressable="true"/>')
    return f'''<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">
  <Metadata>
    <Identity Language="en-US" Id={quoteattr(nama)} Version={quoteattr(versi)} Publisher={quoteattr(penerbit)}/>
    <DisplayName>{escape(tampil)}</DisplayName>
    <Description xml:space="preserve">{escape(deskripsi)}</Description>
    <Tags>{escape(kata_kunci)}</Tags>
    <Categories>{escape(kategori)}</Categories>
    <GalleryFlags>Public</GalleryFlags>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value={quoteattr(mesin)}/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionDependencies" Value=""/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionPack" Value=""/>
      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="workspace"/>
      <Property Id="Microsoft.VisualStudio.Code.LocalizedLanguages" Value=""/>
      <Property Id="Microsoft.VisualStudio.Code.EnabledApiProposals" Value=""/>
      <Property Id="Microsoft.VisualStudio.Code.ExecutesCode" Value="true"/>
    </Properties>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>
  </Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
    <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>{aset_lisensi}
  </Assets>
</PackageManifest>
'''


def tulis_entri(arsip, nama, data):
    info = zipfile.ZipInfo(nama, date_time=WAKTU_BEKU)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    arsip.writestr(info, data)


def main(argv):
    paket = json.loads((FOLDER / "package.json").read_text(
        encoding="utf-8"))
    berkas = kumpulkan_berkas()
    if len(argv) > 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    keluaran = (Path(argv[1]) if len(argv) == 2
                else FOLDER / f"{paket['name']}-{paket['version']}.vsix")
    manifes = buat_manifes(paket, "extension/LICENSE.txt" in berkas)
    tipe = buat_content_types(berkas)
    with zipfile.ZipFile(keluaran, "w") as arsip:
        tulis_entri(arsip, "[Content_Types].xml", tipe)
        tulis_entri(arsip, "extension.vsixmanifest", manifes)
        for nama in sorted(berkas):
            tulis_entri(arsip, nama, berkas[nama].read_bytes())
    print(f"Terbangun: {keluaran}")
    with zipfile.ZipFile(keluaran) as arsip:
        for info in arsip.infolist():
            print(f"  {info.filename}  ({info.file_size} byte)")
    print("Pasang: code --install-extension " + str(keluaran))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
