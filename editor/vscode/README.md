# Dukungan VS Code untuk THE ONES

Ekstensi editor untuk bahasa pemrograman **THE ONES** (berkas
`.ones`):

- penyorotan sintaks (kata kunci, `tafsir:`, teks, angka dan pecahan
  eksak seperti `1/8`, fungsi bawaan, nama `surah`/`ayat`), komentar
  `#`, pasangan kurung, dan aturan indentasi blok (`jika … maka:`,
  `selain:`, `tawakkal:`, `jika_gagal:`, …);
- **LSP** lewat `editor/lsp.py` (server Python 3 pustaka standar,
  tanpa dependensi npm — klien di `extension.js` berbicara JSON-RPC
  langsung, tidak memakai `vscode-languageclient`):
  - *diagnostik* analisis statis saat mengetik: aliran data haram ke
    `ucap()`/`hisab.catat()`/`amanah …: halal`, `amanah` yang diubah,
    pembuka `bismillah`/`niat:` yang hilang, dan galat sintaks
    (dari `alat/analisis.py`; program tidak pernah dijalankan);
  - *hover*: penjelasan Bahasa Indonesia untuk kata kunci
    (`bismillah`, `amanah`, `tabayyun`, `taubat`, `hisab`,
    `tawakkal`, …) dan fungsi bawaan;
  - *completion*: kata kunci + fungsi bawaan.

> Ekstensi ini **belum diterbitkan di VS Code Marketplace**. Pasang
> secara manual dengan salah satu cara di bawah.

## Syarat LSP

Server LSP adalah `editor/lsp.py` di repo THE ONES dan membutuhkan
Python 3. Ekstensi mencarinya dengan urutan:

1. pengaturan `theones.lsp.serverPath` (jalur eksplisit);
2. `../lsp.py` relatif ke folder ekstensi (pas bila ekstensi
   dijalankan dari dalam repo, mis. mode pengembangan/F5);
3. `editor/lsp.py` di akar folder workspace yang terbuka (pas bila
   repo THE ONES dibuka sebagai workspace).

Bila tidak ketemu, ekstensi menampilkan peringatan dan hanya
penyorotan sintaks yang bekerja — atur `theones.lsp.serverPath` ke
jalur `editor/lsp.py` di checkout repo-mu untuk mengaktifkan LSP.

Pengaturan (`settings.json`):

```jsonc
{
    "theones.lsp.enabled": true,          // matikan LSP bila false
    "theones.lsp.pythonPath": "python3",  // perintah Python 3
    "theones.lsp.serverPath": ""          // kosong = cari otomatis
}
```

## Cara 1 — salin folder (paling sederhana)

Salin folder ini ke folder ekstensi VS Code, lalu muat ulang jendela
VS Code (*Developer: Reload Window*):

```sh
# Linux / macOS
cp -r editor/vscode ~/.vscode/extensions/theones-0.2.0

# Windows (PowerShell)
Copy-Item -Recurse editor\vscode "$env:USERPROFILE\.vscode\extensions\theones-0.2.0"
```

Lalu buka repo THE ONES sebagai workspace, atau set
`theones.lsp.serverPath` ke `editor/lsp.py` di repo, supaya LSP
ketemu servernya.

## Cara 2 — paket .vsix (tanpa npm)

`bangun-vsix.py` menulis .vsix langsung dengan Python 3 pustaka
standar (format yang sama dengan hasil `vsce package`), jadi Node/npm
tidak diperlukan:

```sh
python3 editor/vscode/bangun-vsix.py   # menghasilkan editor/vscode/theones-0.2.0.vsix
code --install-extension editor/vscode/theones-0.2.0.vsix
```

Alternatif dengan vsce bila Node sudah ada:

```sh
cd editor/vscode
npm install -g @vscode/vsce   # sekali saja
vsce package                  # menghasilkan theones-0.2.0.vsix
code --install-extension theones-0.2.0.vsix
```

Sama seperti cara 1, LSP tetap membutuhkan `editor/lsp.py` dari repo
(lewat workspace atau `theones.lsp.serverPath`).

## Cara 3 — mode pengembangan

Buka folder `editor/vscode` di VS Code lalu tekan `F5`
(*Run Extension*); jendela *Extension Development Host* yang terbuka
sudah mengenali berkas `.ones`, dan LSP langsung jalan karena
`../lsp.py` ada di repo.

## Isi

- `package.json` — deklarasi bahasa `theones` untuk ekstensi `.ones`,
  titik masuk `extension.js`, dan pengaturan `theones.lsp.*`.
- `extension.js` — klien LSP minimal tanpa dependensi: menjalankan
  `python3 editor/lsp.py`, meneruskan buka/ubah/tutup dokumen, dan
  menyediakan diagnostik, hover, serta completion.
- `syntaxes/theones.tmLanguage.json` — grammar TextMate.
- `language-configuration.json` — komentar, kurung, indentasi, lipatan.
- `bangun-vsix.py` — pembangun paket `.vsix` Python murni (tanpa npm).
- `../lsp.py` — server LSP-nya (di luar folder ekstensi ini).

Menjalankan program tetap lewat interpreter:
`python3 theones.py program.ones`, atau sesi interaktif
`python3 repl.py`.
