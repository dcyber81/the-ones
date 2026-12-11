// Klien LSP minimal untuk THE ONES — tanpa dependensi npm.
//
// Ekstensi ini menjalankan server `editor/lsp.py` (Python 3, pustaka
// standar saja) sebagai proses anak dan berbicara JSON-RPC berbingkai
// Content-Length dengannya secara langsung lewat API vscode +
// child_process. Tidak memakai vscode-languageclient, jadi tidak ada
// `npm install` yang dibutuhkan: salin folder ini ke folder ekstensi
// VS Code dan ia langsung bekerja (selama lsp.py ketemu, lihat
// cariServer() di bawah dan pengaturan theones.lsp.serverPath).
//
// Fitur dari server: diagnostik analisis statis (aliran haram,
// amanah diubah, pembuka hilang, sintaks), hover penjelasan kata
// kunci/fungsi bawaan, dan completion kata kunci + fungsi bawaan.
// Penyorotan sintaks tetap dari grammar TextMate dan bekerja walau
// server LSP mati/tidak ketemu.

const vscode = require('vscode');
const childProcess = require('child_process');
const fs = require('fs');
const path = require('path');

let klien = null;
let saluranLog = null;

function log(pesan) {
    if (saluranLog) {
        saluranLog.appendLine(pesan);
    }
}

// Cari editor/lsp.py. Urutan:
//   1. pengaturan theones.lsp.serverPath (jalur eksplisit);
//   2. ../lsp.py relatif ke folder ekstensi (repo: editor/vscode ->
//      editor/lsp.py) — kasus mode pengembangan / F5;
//   3. ./lsp.py di dalam folder ekstensi (bila disalin bersama);
//   4. editor/lsp.py di akar tiap folder workspace yang terbuka.
function cariServer(context) {
    const konfig = vscode.workspace.getConfiguration('theones.lsp');
    const eksplisit = (konfig.get('serverPath') || '').trim();
    if (eksplisit) {
        return fs.existsSync(eksplisit) ? eksplisit : null;
    }
    const calon = [
        path.join(context.extensionPath, '..', 'lsp.py'),
        path.join(context.extensionPath, 'lsp.py'),
        path.join(context.extensionPath, '..', '..', 'editor', 'lsp.py'),
    ];
    for (const folder of vscode.workspace.workspaceFolders || []) {
        calon.push(path.join(folder.uri.fsPath, 'editor', 'lsp.py'));
    }
    for (const jalur of calon) {
        if (fs.existsSync(jalur)) {
            return jalur;
        }
    }
    return null;
}

class KlienLSP {
    constructor(pythonPath, jalurServer) {
        this.proses = childProcess.spawn(pythonPath, [jalurServer], {
            stdio: ['pipe', 'pipe', 'pipe'],
        });
        this.penyangga = Buffer.alloc(0);
        this.idBerikut = 1;
        this.menunggu = new Map(); // id -> {resolve, reject}
        this.diagnostik = vscode.languages.createDiagnosticCollection('theones');
        this.siap = false;
        this.mati = false;

        this.proses.stdout.on('data', (potong) => this.terima(potong));
        this.proses.stderr.on('data', (potong) => {
            log('[server] ' + potong.toString('utf8').trimEnd());
        });
        this.proses.on('error', (galat) => {
            this.mati = true;
            log('Gagal menjalankan server LSP: ' + galat.message);
            vscode.window.showWarningMessage(
                'THE ONES: server LSP gagal dijalankan (' + galat.message +
                '). Periksa pengaturan theones.lsp.pythonPath. ' +
                'Penyorotan sintaks tetap bekerja.');
            this.tolakSemua(galat);
        });
        this.proses.on('exit', (kode) => {
            const takTerduga = !this.mati && kode !== 0;
            this.mati = true;
            this.siap = false;
            if (takTerduga) {
                log('Server LSP berhenti dengan kode ' + kode);
            }
            this.tolakSemua(new Error('server LSP berhenti'));
        });
    }

    tolakSemua(galat) {
        for (const { reject } of this.menunggu.values()) {
            reject(galat);
        }
        this.menunggu.clear();
    }

    kirim(pesan) {
        if (this.mati || !this.proses.stdin.writable) {
            return;
        }
        const badan = Buffer.from(JSON.stringify(pesan), 'utf8');
        this.proses.stdin.write(
            'Content-Length: ' + badan.length + '\r\n\r\n');
        this.proses.stdin.write(badan);
    }

    minta(metode, params) {
        if (this.mati) {
            return Promise.reject(new Error('server LSP tidak berjalan'));
        }
        const id = this.idBerikut++;
        return new Promise((resolve, reject) => {
            this.menunggu.set(id, { resolve, reject });
            this.kirim({ jsonrpc: '2.0', id, method: metode, params });
            setTimeout(() => {
                if (this.menunggu.delete(id)) {
                    reject(new Error('server LSP tidak menjawab ' + metode));
                }
            }, 5000);
        });
    }

    beriTahu(metode, params) {
        this.kirim({ jsonrpc: '2.0', method: metode, params });
    }

    terima(potong) {
        this.penyangga = Buffer.concat([this.penyangga, potong]);
        for (;;) {
            const akhirHeader = this.penyangga.indexOf('\r\n\r\n');
            if (akhirHeader === -1) {
                return;
            }
            const header = this.penyangga
                .slice(0, akhirHeader).toString('ascii');
            const cocok = /Content-Length:\s*(\d+)/i.exec(header);
            if (!cocok) {
                // Header rusak: buang sampai akhir header, coba lagi.
                this.penyangga = this.penyangga.slice(akhirHeader + 4);
                continue;
            }
            const panjang = parseInt(cocok[1], 10);
            const awalBadan = akhirHeader + 4;
            if (this.penyangga.length < awalBadan + panjang) {
                return; // badan belum lengkap
            }
            const badan = this.penyangga
                .slice(awalBadan, awalBadan + panjang).toString('utf8');
            this.penyangga = this.penyangga.slice(awalBadan + panjang);
            let pesan;
            try {
                pesan = JSON.parse(badan);
            } catch (galat) {
                log('Pesan server tidak bisa di-parse: ' + galat.message);
                continue;
            }
            this.tangani(pesan);
        }
    }

    tangani(pesan) {
        if (pesan.id !== undefined && pesan.id !== null &&
                this.menunggu.has(pesan.id)) {
            const { resolve, reject } = this.menunggu.get(pesan.id);
            this.menunggu.delete(pesan.id);
            if (pesan.error) {
                reject(new Error(pesan.error.message || 'galat server'));
            } else {
                resolve(pesan.result);
            }
            return;
        }
        if (pesan.method === 'textDocument/publishDiagnostics') {
            this.terapkanDiagnostik(pesan.params || {});
        }
        // Notification server lain diabaikan.
    }

    terapkanDiagnostik(params) {
        if (!params.uri) {
            return;
        }
        const uri = vscode.Uri.parse(params.uri);
        const daftar = (params.diagnostics || []).map((d) => {
            const rentang = new vscode.Range(
                d.range.start.line, d.range.start.character,
                d.range.end.line, d.range.end.character);
            const keparahan = d.severity === 1
                ? vscode.DiagnosticSeverity.Error
                : d.severity === 2
                    ? vscode.DiagnosticSeverity.Warning
                    : vscode.DiagnosticSeverity.Information;
            const diagnostik = new vscode.Diagnostic(
                rentang, d.message, keparahan);
            diagnostik.source = d.source || 'theones';
            if (d.code !== undefined) {
                diagnostik.code = d.code;
            }
            return diagnostik;
        });
        this.diagnostik.set(uri, daftar);
    }

    async mulai() {
        const folder = (vscode.workspace.workspaceFolders || [])[0];
        await this.minta('initialize', {
            processId: process.pid,
            rootUri: folder ? folder.uri.toString() : null,
            capabilities: {},
        });
        this.beriTahu('initialized', {});
        this.siap = true;
    }

    async berhenti() {
        if (this.mati) {
            return;
        }
        this.mati = true; // cegah peringatan "berhenti tak terduga"
        try {
            await Promise.race([
                this.minta('shutdown', null),
                new Promise((resolve) => setTimeout(resolve, 1000)),
            ]);
            this.beriTahu('exit', null);
        } catch (galat) {
            // Server sudah tidak menjawab; bunuh saja di bawah.
        }
        const proses = this.proses;
        setTimeout(() => {
            if (!proses.killed) {
                proses.kill();
            }
        }, 500);
        this.diagnostik.dispose();
    }
}

function dokumenTheOnes(dok) {
    return dok && dok.languageId === 'theones';
}

async function activate(context) {
    saluranLog = vscode.window.createOutputChannel('THE ONES');
    context.subscriptions.push(saluranLog);

    const konfig = vscode.workspace.getConfiguration('theones.lsp');
    if (!konfig.get('enabled', true)) {
        log('LSP dimatikan lewat theones.lsp.enabled; ' +
            'hanya penyorotan sintaks yang aktif.');
        return;
    }

    const jalurServer = cariServer(context);
    if (!jalurServer) {
        log('editor/lsp.py tidak ditemukan; LSP tidak dijalankan.');
        vscode.window.showWarningMessage(
            'THE ONES: editor/lsp.py tidak ditemukan, jadi diagnostik/' +
            'hover/completion tidak aktif. Atur theones.lsp.serverPath ' +
            'ke jalur lsp.py dari repo THE ONES. Penyorotan sintaks ' +
            'tetap bekerja.');
        return;
    }

    const pythonPath = (konfig.get('pythonPath') || 'python3').trim() ||
        'python3';
    log('Menjalankan server LSP: ' + pythonPath + ' ' + jalurServer);
    klien = new KlienLSP(pythonPath, jalurServer);
    context.subscriptions.push({ dispose: () => klien && klien.berhenti() });

    try {
        await klien.mulai();
    } catch (galat) {
        log('Initialize LSP gagal: ' + galat.message);
        return;
    }

    const kirimBuka = (dok) => {
        if (dokumenTheOnes(dok)) {
            klien.beriTahu('textDocument/didOpen', {
                textDocument: {
                    uri: dok.uri.toString(),
                    languageId: dok.languageId,
                    version: dok.version,
                    text: dok.getText(),
                },
            });
        }
    };
    vscode.workspace.textDocuments.forEach(kirimBuka);
    context.subscriptions.push(
        vscode.workspace.onDidOpenTextDocument(kirimBuka));

    // didChange didebounce per dokumen: sinkronisasi penuh (teks utuh).
    const timerUbah = new Map();
    context.subscriptions.push(
        vscode.workspace.onDidChangeTextDocument((kejadian) => {
            const dok = kejadian.document;
            if (!dokumenTheOnes(dok)) {
                return;
            }
            const kunci = dok.uri.toString();
            clearTimeout(timerUbah.get(kunci));
            timerUbah.set(kunci, setTimeout(() => {
                timerUbah.delete(kunci);
                klien.beriTahu('textDocument/didChange', {
                    textDocument: { uri: kunci, version: dok.version },
                    contentChanges: [{ text: dok.getText() }],
                });
            }, 300));
        }));

    context.subscriptions.push(
        vscode.workspace.onDidCloseTextDocument((dok) => {
            if (dokumenTheOnes(dok)) {
                klien.beriTahu('textDocument/didClose', {
                    textDocument: { uri: dok.uri.toString() },
                });
                klien.diagnostik.delete(dok.uri);
            }
        }));

    context.subscriptions.push(
        vscode.languages.registerHoverProvider(
            { language: 'theones' },
            {
                async provideHover(dok, posisi) {
                    try {
                        const hasil = await klien.minta(
                            'textDocument/hover', {
                                textDocument: { uri: dok.uri.toString() },
                                position: {
                                    line: posisi.line,
                                    character: posisi.character,
                                },
                            });
                        if (!hasil || !hasil.contents) {
                            return null;
                        }
                        const md = new vscode.MarkdownString(
                            hasil.contents.value || '');
                        const rentang = hasil.range
                            ? new vscode.Range(
                                hasil.range.start.line,
                                hasil.range.start.character,
                                hasil.range.end.line,
                                hasil.range.end.character)
                            : undefined;
                        return new vscode.Hover(md, rentang);
                    } catch (galat) {
                        return null;
                    }
                },
            }));

    context.subscriptions.push(
        vscode.languages.registerCompletionItemProvider(
            { language: 'theones' },
            {
                async provideCompletionItems(dok, posisi) {
                    try {
                        const hasil = await klien.minta(
                            'textDocument/completion', {
                                textDocument: { uri: dok.uri.toString() },
                                position: {
                                    line: posisi.line,
                                    character: posisi.character,
                                },
                            });
                        const items = Array.isArray(hasil)
                            ? hasil
                            : (hasil && hasil.items) || [];
                        return items.map((item) => {
                            const jenis = item.kind === 14
                                ? vscode.CompletionItemKind.Keyword
                                : item.kind === 3
                                    ? vscode.CompletionItemKind.Function
                                    : vscode.CompletionItemKind.Variable;
                            const ci = new vscode.CompletionItem(
                                item.label, jenis);
                            ci.detail = item.detail;
                            if (item.documentation) {
                                ci.documentation = new vscode.MarkdownString(
                                    item.documentation.value || '');
                            }
                            if (item.insertText) {
                                ci.insertText = item.insertTextFormat === 2
                                    ? new vscode.SnippetString(item.insertText)
                                    : item.insertText;
                            }
                            return ci;
                        });
                    } catch (galat) {
                        return [];
                    }
                },
            },
            '.'));
}

async function deactivate() {
    if (klien) {
        const k = klien;
        klien = null;
        await k.berhenti();
    }
}

module.exports = { activate, deactivate };
