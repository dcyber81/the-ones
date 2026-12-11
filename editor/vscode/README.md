# Dukungan VS Code untuk THE ONES

Ekstensi editor sederhana untuk bahasa pemrograman **THE ONES**
(berkas `.ones`): penyorotan sintaks (kata kunci, `tafsir:`, teks,
angka dan pecahan eksak seperti `1/8`, fungsi bawaan, nama
`surah`/`ayat`), komentar `#`, pasangan kurung, dan aturan indentasi
blok (`jika … maka:`, `selain:`, `tawakkal:`, `jika_gagal:`, …).

> Ekstensi ini **belum diterbitkan di VS Code Marketplace**. Pasang
> secara manual dengan salah satu cara di bawah.

## Cara 1 — salin folder (paling sederhana)

Salin folder ini ke folder ekstensi VS Code, lalu muat ulang jendela
VS Code (*Developer: Reload Window*):

```sh
# Linux / macOS
cp -r editor/vscode ~/.vscode/extensions/theones-0.1.0

# Windows (PowerShell)
Copy-Item -Recurse editor\vscode "$env:USERPROFILE\.vscode\extensions\theones-0.1.0"
```

## Cara 2 — paket .vsix dengan vsce

```sh
cd editor/vscode
npm install -g @vscode/vsce   # sekali saja
vsce package                  # menghasilkan theones-0.1.0.vsix
code --install-extension theones-0.1.0.vsix
```

## Cara 3 — mode pengembangan

Buka folder `editor/vscode` di VS Code lalu tekan `F5`
(*Run Extension*); jendela *Extension Development Host* yang terbuka
sudah mengenali berkas `.ones`.

## Isi

- `package.json` — deklarasi bahasa `theones` untuk ekstensi `.ones`.
- `syntaxes/theones.tmLanguage.json` — grammar TextMate.
- `language-configuration.json` — komentar, kurung, indentasi, lipatan.

Ini hanya penyorotan dan bantuan edit; menjalankan program tetap lewat
interpreter: `python3 theones.py program.ones`, atau sesi interaktif
`python3 repl.py`.
