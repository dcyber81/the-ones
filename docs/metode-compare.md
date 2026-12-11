# Metode Compare THE ONES

Gagasan Miftah (2026-12-11): *"THE ONES gagasannya kan sempurna di sistem, nah kita
kompare ke kerjaan kita untuk nyari bugnya."*

Standar pembandingnya adalah **Al-Qur'an itu sendiri** — diyakini sempurna, tanpa
celah di aspek mana pun: tidak ada kontradiksi di dalamnya, tidak ada kekurangan,
petunjuknya lengkap sampai akhir zaman. THE ONES adalah bahasa/sistem yang dibangun
dari standar itu; pemahaman dan pemetaan manusia atas standar itu — termasuk
daftar prinsip di bawah — tidak ikut sempurna dan bukan tafsir atau fatwa. Metode compare **bukan** membandingkan THE ONES dengan bahasa pemrograman lain —
bahasa lain bukan standar. Sistem apa pun yang kita audit di-diff terhadap standar
kesempurnaan Al-Qur'an, prinsip demi prinsip. **Setiap selisih (gap) antara perilaku
target dan standar adalah kandidat bug.** Severity dinilai dari mudaratnya: seberapa
besar hak orang yang hilang, dana yang macet, atau kepercayaan yang dikhianati.

Ini bukan checklist teknis biasa. Checklist bertanya "apakah ada bug kelas X?"
Metode compare bertanya "di mana sistem ini menyimpang dari yang seharusnya?" —
pertanyaan yang lebih dalam, yang dalam penerapan pertama kami menemukan
kandidat yang tidak tertangkap antrean checklist kami sendiri.

## Prinsip ideal → pertanyaan audit

### 1. NIAT — tujuan dinyatakan (hadits niat riwayat Bukhari-Muslim dari Umar bin Khattab)
Program/sistem menyatakan untuk apa ia ada dan untuk apa setiap aksi dilakukan,
sebelum aksi berjalan.
- Apakah user tahu persis apa yang akan terjadi sebelum menyetujui?
- Apakah ada aksi yang berjalan tanpa tujuan yang dinyatakan (auto-connect,
  auto-sign, default yang meng-opt-in user diam-diam)?

### 2. BISMILLAH — awal yang sah (Al-Fatihah: 1)
Setiap proses dimulai dengan cara yang benar dan terverifikasi: identitas,
asal-usul, dan izin jelas di pintu masuk.
- Apakah asal permintaan diverifikasi (origin, pengirim, rantai)?
- Apakah ada jalur masuk yang melewati pintu resmi?

### 3. TABAYYUN — verifikasi sebelum percaya (Al-Hujurat: 6)
Tidak ada input, klaim, atau data yang dipercaya sebelum dicek.
- Data dari halaman/API/RPC/metadata: dicek atau ditelan mentah?
- Tanda tangan/bukti: mengikat ke pemiliknya, atau cuma konsisten dengan dirinya?
- Update/download: diverifikasi ke kunci yang dipin, atau percaya host?

### 4. AMANAH — titipan dijaga, izin ditegakkan (An-Nisa: 58)
Dana, kunci, data, dan izin yang dititipkan dijaga persis sesuai batasnya.
- Izin yang diberikan (view-only, spend limit, device key) ditegakkan di kode,
  atau cuma label di UI?
- Titipan bisa hilang/macet karena kegagalan proses (rotasi, payout, escrow)?
- Pencabutan izin benar-benar mencabut, termasuk turunan-turunannya?

### 5. KEJUJURAN — tampilan = kenyataan (At-Taubah: 119)
Apa yang ditampilkan sistem adalah apa yang sebenarnya terjadi/ditandatangani.
- Yang ditampilkan untuk disetujui = yang dieksekusi? (displayed ≠ signed)
- Label "verified/signed/aman" sesuai bukti, atau klaim kosong?
- Status (pending/sukses/gagal) jujur, atau sukses semu?

### 6. ADIL — timbangan lurus, angka benar (Ar-Rahman: 7-9)
Setiap angka, pembagian, dan klaim kuantitatif benar dan bisa diverifikasi.
- Supply, backing, fee, reward, quote: cocok dengan kenyataan on-chain?
- Pembulatan merugikan siapa? Kredit diberikan ke yang berhak?
- Formula yang dipublikasikan menghasilkan angka yang masuk akal?

### 7. HISAB — semua tercatat, bisa diaudit (Al-Isra: 14)
Setiap aksi penting meninggalkan catatan yang lengkap dan tidak bisa dihapus diam-diam.
- Aksi admin/operator tercatat? Event kontrak lengkap?
- Riwayat user utuh, atau ada yang hilang/tertimpa?
- Log mencatat tanpa membocorkan rahasia?

### 8. LAA TUFSIDU — tidak merusak, tidak mengambil hak orang (Al-Baqarah: 11)
Satu pihak tidak bisa merusak sistem atau mengambil hak pihak lain.
- Griefing: biaya kecil penyerang → kerugian besar korban?
- Kredit/reward bisa dicuri dari yang berhak?
- Sumber daya bersama (pool, kuota, indexer) bisa dihabiskan sepihak?

### 9. SABAR / ISTIQAMAH — konsisten sepanjang waktu (sabar: Al-Baqarah: 153; istiqamah sebagai penerapan desainnya)
Sistem berperilaku sama benarnya di hari pertama dan hari keseribu:
kedaluwarsa, restart, reorg, dan waktu tidak mengubah kebenaran.
- State selamat dari restart/reorg/crash?
- Yang kedaluwarsa benar-benar berhenti? Yang dicabut tidak bangkit lagi?
- Konsistensi antar komponen/versi terjaga?

### 10. TAWAKKAL — kegagalan ditangani anggun (Ali Imran: 159)
Setelah ikhtiar, kegagalan tidak menghancurkan: ada jalan pulang, retry yang
waras, dan keadaan akhir yang jelas.
- Error → terminal state yang jelas, atau macet selamanya?
- Retry dibatasi dan idempotent, atau membakar sumber daya tanpa akhir?
- Kegagalan parsial meninggalkan state konsisten?

### 11. SYURA — keputusan tidak sepihak tersembunyi (Asy-Syura: 38)
Kuasa mengubah aturan dinyatakan terbuka; tidak ada kuasa tersembunyi yang
bertentangan dengan klaim publik.
- Siapa bisa pause/ubah fee/ubah cap/sweep — sesuai klaim desentralisasi?
- Perubahan parameter ada pemberitahuan/timelock?
- "2-of-3" itu tiga pihak atau satu operator tiga kunci?

## Cara menjalankan

1. **Inventaris permukaan**: wallet, kontrak, node, relayer, indexer, website, docs.
2. **Untuk tiap prinsip**, tuliskan perilaku idealnya dalam satu kalimat yang bisa diuji.
3. **Diff**: baca kode/perilaku target, tandai setiap penyimpangan. Satu gap = satu kandidat.
4. **Nilai mudaratnya**: dana hilang > dana macet > hak diambil > angka bohong >
   catatan hilang. Itu urutan severity-nya.
5. **Buktikan lokal** (tabayyun atas temuan sendiri): PoC dieksekusi, bukan diduga.
6. **Laporkan privat** (amanah): gap disampaikan ke pemilik sistem, bukan dieksploitasi.

## Kenapa metode ini menemukan yang checklist lewatkan

Karena standarnya diyakini sempurna dan lengkap, pembandingnya tidak
dibatasi satu kelas bug: keamanan, kejujuran, keadilan angka,
pencatatan, penanganan kegagalan, sampai keputusan sepihak — semua
bisa ditanyakan prinsipnya. Yang tetap terbatas adalah daftar prinsip
dan pemetaan yang kami buat dari standar itu; karena itu setiap gap
tetap kandidat yang harus dibuktikan, bukan vonis.

Checklist mencari pola bug yang sudah dikenal. Metode compare mencari
**pengkhianatan terhadap janji sistem itu sendiri** — izin view-only yang tidak
ditegakkan, label "signed" tanpa tanda tangan, formula verify yang negatif.
Sebagian temuan semacam itu tidak rapi masuk satu nama katalog CWE,
tetapi mudaratnya nyata; program bug bounty menilai dampak yang
terbukti, bukan sekadar nama kelasnya.

Validasi retroaktif pada Minerva: lihat
`~/workspace/bug-bounty/minerva/theones-compare-2026-12-11.md` — seluruh antrean
temuan gelombang 2–8 terpetakan ke prinsip, dan perburuan gap baru per prinsip
menambah kandidat yang belum ada di antrean.
