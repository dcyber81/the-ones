# THE ONES dalam Sistem Komputing

**Penggagas:** Miftahul Amin (Miftah), 11 Desember 2026.

THE ONES tidak berhenti sebagai bahasa pemrograman. Prinsip yang sama —
yang standarnya adalah Al-Qur'an yang diyakini sempurna, tanpa celah
dalam segala aspek — bisa diterapkan sebagai analogi desain ke lapisan
di bawah bahasa: **sistem komputing itu sendiri**, dari kernel sampai
jaringan. Pemetaan ini rancangan manusia, bukan tafsir dan bukan fatwa
atas suatu sistem. Dokumen ini memetakan prinsip ke lapisan sistem,
dan folder `sistem/` membuktikan sebagian petanya dengan prototipe
yang benar-benar berjalan.

## Peta prinsip → lapisan sistem

| Prinsip | Lapisan sistem | Wujud teknisnya |
|---|---|---|
| **Niat** | Manifest proses | Setiap program/proses wajib menyatakan tujuannya sebelum berjalan; sistem menolak proses tanpa niat. Bukan metadata hiasan — izin (capability) diturunkan dari niat yang dinyatakan. |
| **Bismillah** | Awal yang sah | Titik masuk tunggal yang terverifikasi: boot dan exec hanya lewat gerbang yang sah, tidak ada jalan pintas masuk ke tengah sistem. |
| **Tabayyun** | Verified boot + validasi masukan | Setiap tahap boot memverifikasi tahap berikutnya; setiap data dari luar diverifikasi sebelum dipercaya. "Jangan duga-duga" sebagai aturan kernel. |
| **Amanah** | Proteksi memori & capability | Memori titipan tidak bisa diubah/diakses di luar izin. Capability adalah amanah yang ditegakkan mesin: yang dititipkan dijaga, bukan sekadar dijanjikan. |
| **Halal/haram** | Taint tracking IPC & aliran data | Data belum terverifikasi berstatus haram dan menular lewat pipa, soket, dan berkas; ia tidak bisa masuk konteks halal (tampilan pengguna, catatan audit, titipan) tanpa `taubat()` — sanitasi yang terbukti. |
| **Adil** | Scheduler | Timbangan lurus: waktu CPU dibagi menurut hak (bobot) tiap proses, terukur dengan indeks keadilan — bukan siapa paling rakus atau paling dulu berteriak. |
| **Hisab** | Audit log | Setiap operasi penting tercatat dan bisa diaudit ulang, termasuk kegagalan. Catatan tidak bisa dihapus diam-diam oleh yang dicatat. |
| **Laa tufsidu** | Sandboxing | Proses tidak bisa merusak di luar wilayahnya: tidak menyerang, tidak mengambil hak proses lain, tidak menguras sumber daya bersama. |
| **Tawakkal** | Fault tolerance & supervisi | Ikhtiar dulu (retry, redundansi), lalu serahkan dengan anggun: proses yang gagal diawasi supervisor, dimatikan/dihidupkan ulang tanpa menjatuhkan sistem. |
| **Kejujuran** | Tampilan = kenyataan | Apa yang sistem tampilkan ke pengguna adalah apa yang sebenarnya terjadi — status, angka, dan peringatan tidak berbohong. |
| **Syura** | Keputusan tidak sepihak tersembunyi | Perubahan kuasa (admin, kunci, kebijakan) tidak bisa dilakukan satu pihak diam-diam; tercatat dan bisa ditinjau. |
| **Sabar/istiqamah** | Konsistensi & daya tahan | Sistem tetap benar di bawah beban, antrean, dan kegagalan sebagian — tidak menyerah, tidak curang jalan pintas. |

## Yang sudah dibuktikan prototipe (`sistem/`)

- **`sistem/vm.ones`** — mesin virtual bytecode (stack machine) yang
  ditulis murni dalam THE ONES: `PUSH/ADD/SUB/MUL/DIV` (pecahan eksak),
  `LOAD/STORE` dengan pemeriksaan **amanah**, `JMP/JZ`, `CALL/RET`,
  `UCAP`, `HISAB`, `HALT`, plus opcode `HARAM`/`TAUBAT`/`TABAYYUN` —
  taint tracking di tingkat mesin: nilai haram di tumpukan **ditolak**
  oleh `UCAP` dan `HISAB` sampai dibersihkan. Program bytecode tanpa
  header `BISMILLAH` + `NIAT` ditolak berjalan (niat sebagai manifest).
  Batas langkah eksekusi adalah laa tufsidu versi mesin: program
  berputar selamanya dihentikan, bukan dibiarkan merusak.
- **`sistem/compiler.ones`** — compiler subset `.ones` (ekspresi,
  variabel, amanah, `jika/selain`, `ulangi kali/selama`, `ucap`,
  `hisab.catat`) ke bytecode `.tbc` untuk VM di atas.
- **`sistem/jadwal.ones`** — simulator scheduler: **adil** (weighted
  round-robin menurut bobot) lawan **serakah** (bobot terbesar jalan
  sampai selesai), dengan metrik keadilan Jain dan hisab.

Contoh di `sistem/contoh/`: `waris-mini.ones` dan `refrain-mini.ones`
dikompilasi lalu dijalankan di VM; `panggil.tbc` menunjukkan
`CALL/RET`; `haram-ditolak.tbc` membuktikan aliran haram ditolak mesin.

Jalankan:

```bash
python3 theones.py sistem/compiler.ones sistem/contoh/waris-mini.ones > sistem/contoh/waris-mini.tbc
python3 theones.py sistem/vm.ones sistem/contoh/waris-mini.tbc
python3 theones.py sistem/jadwal.ones
```

## Batas jujur

Ini **desain + prototipe yang berjalan**, bukan sistem operasi produksi:
VM-nya berjalan di atas interpreter THE ONES (yang berjalan di atas
runtime bootstrap), belum ada kernel, driver, atau kode mesin native.
Catatan jujur scheduler: adil menang di keadilan (indeks Jain 1,0 lawan
0,653) tetapi rata-rata tunggunya lebih tinggi daripada serakah pada
contoh ini — keadilan dan latensi adalah timbangan yang harus dipilih
sadar, bukan disembunyikan. Nilainya adalah pembuktian arah: prinsip yang sama yang menegakkan
`niat`, `amanah`, `halal/haram`, dan `hisab` di bahasa ternyata bisa
ditegakkan juga di mesin virtual dan scheduler — lapisan demi lapisan
turun ke sistem komputing itu sendiri. Peta jalan berikutnya: bytecode
biner, compiler THE ONES penuh ke bytecode itu, lalu runtime native
sampai bootstrap pensiun (lihat `docs/self-hosting.md`).
