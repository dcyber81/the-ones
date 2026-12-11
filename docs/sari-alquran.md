# Sari Al-Qur'an → THE ONES

Dokumen ini memetakan sari prinsip Al-Qur'an yang masyhur ke dalam
bahasa pemrograman **THE ONES**: fitur bahasa, pustaka, dokumen, dan
contoh program. Setiap baris menyebut prinsip, rujukan surah:ayat,
wujudnya di THE ONES, dan statusnya.

**Batas yang jujur:** ini sari prinsip untuk memandu desain bahasa,
**bukan pengganti tafsir, bukan fatwa, dan bukan klaim bahwa seluruh
kedalaman Al-Qur'an telah habis dipetakan.** Al-Qur'an diyakini
sempurna dan tidak bercelah; pemetaan manusia atasnya tidak ikut
sempurna dan selalu bertumbuh. Rujukan
ayat di sini adalah pintu masuk untuk membaca dan bertabayyun lebih
lanjut kepada Al-Qur'an, tafsir yang mu'tabar, dan ulama — terutama
untuk perkara ibadah dan muamalah yang sungguhan. Rincian yang tidak
disebut Al-Qur'an (jumlah rakaat, nisab/kadar zakat, kadar fitrah)
bersumber dari hadits; fungsi dan batas analoginya ada di
`docs/hadits.md`, dan sumber kitab/perawinya disebut pada baris
terkait di bawah.

Status:

- **Sudah ada** — sudah terwujud sebelum dokumen ini.
- **Baru dibuat** — dibuat bersama dokumen ini.
- **Peta/pola** — prinsipnya tercatat sebagai pola desain/dokumen;
  belum menjadi fitur bahasa khusus.

## 1. Akidah dan tauhid

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Allah Maha Esa; nama THE ONES dari "Qul huwallahu ahad" | Al-Ikhlas: 1-4 | Nama bahasa; satu sumber kebenaran desain dalam `SPEC.md` | Sudah ada |
| Memulai dengan nama Allah (Hud: 41 adalah ucapan Nuh saat menaiki kapal) | Al-Fatihah: 1; Hud: 41 | `bismillah` wajib sebagai baris pertama program | Sudah ada |
| Ikhlas dalam beribadah; niat sebelum amal | Al-Bayyinah: 5 (ikhlas); hadits "innamal a'malu binniyyat" riwayat Bukhari-Muslim dari Umar bin Khattab (niat) | `niat: "..."` wajib; program tanpa niat ditolak | Sudah ada |
| Allah Maha Hidup, Maha Mengurus, tidak mengantuk dan tidak tidur | Al-Baqarah: 255 | Kesadaran bahwa sistem manusia terbatas; `tawakkal` sesudah ikhtiar, bukan mengandalkan mesin | Peta/pola |
| Iman kepada Allah, malaikat, kitab, rasul, dan tidak membeda-bedakan rasul | Al-Baqarah: 285 | Dokumen ini menghormati seluruh risalah; kisah para nabi dipetakan sebagai pola pada §7 | Baru dibuat |
| Segala sesuatu diciptakan menurut ukuran | Al-Qamar: 49 | Pecahan eksak, timbangan lurus, tidak ada pembulatan diam-diam | Sudah ada |
| Hanya kepada Allah menyembah dan memohon pertolongan; bertawakkal sesudah berazam | Al-Fatihah: 5; Ali Imran: 159 | Blok `tawakkal`/`jika_gagal`: ikhtiar, lalu serahkan dengan anggun | Sudah ada |

## 2. Ibadah

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Shalat adalah kewajiban yang ditentukan waktunya; jumlah rakaat fardhu (2-4-4-3-4) dari sunnah | An-Nisa: 103; hadits rakaat riwayat Bukhari-Muslim dari Aisyah, dan "shalatlah sebagaimana kalian melihatku shalat" riwayat Bukhari dari Malik bin al-Huwairits | `aplikasi/jadwal-ibadah.ones` (template jam yang disunting pengguna); `pustaka/ibadah.ones`: `nama_shalat()`, `rakaat_shalat()`, `total_rakaat_fardhu()` | Sudah ada + baru dibuat |
| Zakat membersihkan dan menyucikan harta; kadar dan nisabnya dari hadits | At-Taubah: 103; Al-Baqarah: 43; mal 1/40 riwayat Bukhari (surat Abu Bakar kepada Anas), nisab 20 dinar ≈ 85 gram emas riwayat Abu Dawud-Tirmidzi dari Ali, pertanian 1/10-1/20 riwayat Bukhari dari Ibnu Umar, nisab pertanian 5 wasaq ≈ ±653 kg dalam model riwayat Bukhari-Muslim dari Abu Sa'id al-Khudri, fitrah 1 sha' ≈ 5/2 kg dalam model riwayat Bukhari-Muslim dari Ibnu Umar | `pustaka/zakat.ones`; `examples/zakat.ones` | Sudah ada |
| Puasa melatih takwa; yang sakit/bepergian mengganti hari lain | Al-Baqarah: 183-185 | `pustaka/ibadah.ones`: `qada_puasa()` | Baru dibuat |
| Fidyah memberi makan orang miskin disebut bagi yang disebut ayat 184; siapa persisnya yang wajib fidyah dan kadarnya rincian fiqh yang berbeda antarpendapat | Al-Baqarah: 184 | `fidyah_puasa(hari, biaya_makan_per_hari)` — biaya menjadi parameter terbuka, bukan penetapan kadar | Baru dibuat |
| Kafarat sumpah: memberi makan sepuluh miskin, memberi pakaian, atau memerdekakan budak; bila tidak mampu, puasa tiga hari | Al-Ma'idah: 89 | `kafarat_sumpah_makan()`, `kafarat_sumpah_puasa()` | Baru dibuat |
| Kafarat zhihar berurutan: memerdekakan budak; bila tidak mampu puasa dua bulan berturut-turut; bila tidak mampu memberi makan enam puluh miskin | Al-Mujadilah: 3-4 | `urutan_kafarat_zhihar()`, `kafarat_zhihar_makan()` | Baru dibuat |
| Haji bagi yang mampu menempuh perjalanan | Ali Imran: 97; Al-Baqarah: 196-203 | `manasik_haji()` — checklist garis besar untuk belajar | Baru dibuat |
| Dzikir menenangkan hati; hitungan tasbih/tahmid/takbir 33 kali sesudah shalat dari hadits | Ar-Ra'd: 28; riwayat Muslim dari Abu Hurairah (33 kali masing-masing; tasbih Fatimah riwayat Bukhari-Muslim dari Ali adalah 33/33/34, varian lain) | Penghitung dzikir 33×3 dalam `aplikasi/jadwal-ibadah.ones`; refrain dalam `examples/refrain.ones` | Sudah ada |
| Berdoa kepada Allah | Ghafir: 60 | Niat dan doa menjadi pembuka program; belum ada fitur khusus | Peta/pola |
| Membaca Al-Qur'an dengan tartil | Al-Muzzammil: 4 | Tutorial membaca/menulis program perlahan dalam `docs/belajar.md` | Sudah ada |

Contoh berjalan: `examples/ibadah.ones` dan `examples/zakat.ones`.

## 3. Muamalah

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Allah menghalalkan jual beli dan mengharamkan riba | Al-Baqarah: 275 | `pustaka/muamalah.ones`: `tambahan_pinjaman()`, `indikasi_riba_pinjaman()` | Baru dibuat |
| Utang-piutang sampai waktu tertentu hendaklah dicatat dengan benar | Al-Baqarah: 282 | `catat_utang()`, `tambah_saksi()`, `bayar_utang()` dengan sisa dan status | Baru dibuat |
| Beri tangguh kepada yang kesulitan sampai ia lapang | Al-Baqarah: 280 | Prinsip desain catatan utang: tenggat eksplisit, tidak ada bunga keterlambatan dalam model | Baru dibuat |
| Perdagangan atas dasar suka sama suka | An-Nisa: 29 | `akad_jual_beli()` mencatat ridha kedua pihak; `akad_jelas()` memeriksanya | Baru dibuat |
| Penuhi akad-akad | Al-Ma'idah: 1 | Akad sebagai kamus data yang utuh dan bisa diaudit; `hisab.catat()` | Baru dibuat |
| Jangan makan harta sesama dengan jalan batil | Al-Baqarah: 188; An-Nisa: 29 | Tipe `halal`/`haram`: data/dana kotor tidak mengalir tanpa `taubat()` | Sudah ada |
| Sempurnakan takaran dan timbangan dengan adil | Al-An'am: 152; Hud: 85; Al-Mutaffifin: 1-3 | `selisih_timbangan()`, `timbangan_adil()`; pecahan eksak bahasa | Baru dibuat |
| Amanah disampaikan kepada yang berhak | An-Nisa: 58 | Kata kunci `amanah`; `amanah: halal` menolak data haram | Sudah ada |
| Bagi hasil menurut kesepakatan yang jelas (ridha dan pemenuhan akad sebagai prinsip umum, bukan dalil khusus nisbah tertentu) | An-Nisa: 29; Al-Ma'idah: 1 | `bagi_hasil(keuntungan, nisbah)` dengan pecahan eksak; nisbah dari kesepakatan para pihak | Baru dibuat |

Contoh berjalan: `examples/muamalah.ones`.

## 4. Akhlak

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Berkata benar dan bersama orang yang benar | At-Taubah: 119 | Tampilan harus sama dengan kenyataan; metode compare dalam `docs/metode-compare.md` | Sudah ada |
| Sabar dan shalat sebagai penolong | Al-Baqarah: 153 | `ulangi` yang istiqamah; antrean dan pantauan yang tidak berhenti pada kegagalan pertama | Sudah ada |
| Syukur menambah nikmat | Ibrahim: 7 | `examples/refrain.ones`: setiap nikmat dijawab refrain Ar-Rahman | Sudah ada |
| Hamba Ar-Rahman berjalan dengan rendah hati | Al-Furqan: 63 | Galat dwibahasa yang ramah dan memberi petunjuk, bukan menghakimi | Sudah ada |
| Jauhi banyak prasangka; jangan mencari-cari kesalahan dan menggunjing | Al-Hujurat: 12 | `tabayyun()` sebelum percaya; husnuzan sebagai pola memeriksa bukti, bukan menuduh | Sudah ada |
| Setiap ucapan dicatat pengawas yang siap mencatat | Qaf: 18 | `ucap()` menolak data haram; `hisab.catat()` mencatat yang disampaikan | Sudah ada |
| Memaafkan dan menahan amarah | Ali Imran: 134 | `tawakkal` menangkap galat tanpa menjatuhkan seluruh program | Sudah ada |
| Penuhi janji, karena janji akan diminta pertanggungjawaban | Al-Isra: 34 | Akad dan catatan utang dalam `pustaka/muamalah.ones` | Baru dibuat |
| Berlaku adil dan berbuat ihsan | An-Nahl: 90 | Prinsip ADIL dan IHSAN dalam README; scheduler adil `sistem/jadwal.ones` | Sudah ada |
| Jangan berbuat kerusakan di bumi | Al-Baqarah: 11; Al-A'raf: 56 | Prinsip laa tufsidu: sandbox, tidak mengambil hak orang, tidak merusak sistem | Sudah ada |

## 5. Keluarga dan waris

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Pasangan diciptakan agar cenderung dan merasa tenteram; ada mawaddah dan rahmah | Ar-Rum: 21 | Pola desain aplikasi keluarga/keuangan yang menjaga ketenteraman, bukan sekadar angka | Peta/pola |
| Bergaullah dengan pasangan secara patut | An-Nisa: 19 | Akhlak muamalah keluarga dicatat sebagai prinsip; belum ada fitur khusus | Peta/pola |
| Berbuat baik kepada kedua orang tua | Al-Isra: 23-24 | Prioritas amanah keluarga dalam aplikasi keuangan/laporan | Peta/pola |
| Anak disusui dan nafkah diatur dengan patut | Al-Baqarah: 233 | Prinsip kebutuhan dan kemampuan dalam perencanaan keluarga | Peta/pola |
| Laki-laki dan perempuan mempunyai bagian dari harta peninggalan | An-Nisa: 7 | `pustaka/waris.ones` menghitung bagian pokok dengan pecahan eksak | Sudah ada |
| Bagian anak, orang tua, suami, istri ditetapkan; sisa untuk kerabat laki-laki terdekat dari hadits | An-Nisa: 11-12; hadits "alhiqul fara'idha bi ahliha…" riwayat Bukhari-Muslim dari Ibnu Abbas | `hitung_waris()` cakupan sederhana; contoh `examples/waris.ones`; dalam kasus yang dimodelkan total bagian sama dengan harta | Sudah ada |
| Wasiat dan utang didahulukan sebelum pembagian | An-Nisa: 11-12 | Dicatat sebagai batas cakupan pustaka waris: belum dimodelkan, harus diselesaikan sebelum hitung | Sudah ada |

## 6. Keadilan dan kepemimpinan

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Sampaikan amanah dan tetapkan hukum dengan adil | An-Nisa: 58 | `amanah`; metode compare; audit yang tidak sepihak | Sudah ada |
| Tegakkan keadilan walau terhadap diri sendiri dan kerabat | An-Nisa: 135 | Severity dan angka dilaporkan jujur, termasuk yang tidak menguntungkan diri sendiri | Sudah ada |
| Jangan biarkan kebencian mendorong berlaku tidak adil | Al-Ma'idah: 8 | Bukti sebelum kesimpulan: `tabayyun()` dan harness/tes | Sudah ada |
| Urusan diputuskan dengan musyawarah | Asy-Syura: 38 | Prinsip SYURA; keputusan besar dimusyawarahkan | Sudah ada |
| Bermusyawarah lalu bertawakkal | Ali Imran: 159 | Syura dalam proses, `tawakkal` dalam bahasa | Sudah ada |
| Allah menyuruh adil, ihsan, dan memberi kepada kerabat | An-Nahl: 90 | Scheduler adil, bagi hasil eksak, zakat dan waris | Sudah ada |
| Pemimpin/pekerja yang kuat dan amanah | Al-Qasas: 26 | Pola memilih penanggung jawab: mampu dan dapat dipercaya | Peta/pola |

## 7. Kisah para nabi sebagai pola

Kisah dalam Al-Qur'an adalah pelajaran dan pola, bukan sekadar cerita.
Di THE ONES pola-pola itu menjadi cara merancang program dan kerja:

| Pola | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Sabar Ayyub dalam ujian dan tetap kembali kepada Allah | Al-Anbiya: 83-84; Shad: 41-44 | Istiqamah saat sistem gagal; `tawakkal` tidak menghapus ikhtiar | Peta/pola |
| Ketaatan dan tawakkal Ibrahim | As-Saffat: 102-107; Al-Anbiya: 69 | Berani menjalankan yang benar sesudah tabayyun; menyerahkan hasil kepada Allah | Peta/pola |
| Manajemen Yusuf: simpan hasil masa lapang dalam bulirnya untuk masa sulit, sisakan benih | Yusuf: 47-49 | `examples/manajemen-yusuf.ones`: perencanaan 7 tahun lapang + 7 tahun sulit + tahun hujan | Baru dibuat |
| Yusuf amanah dan berpengetahuan dalam mengelola perbendaharaan | Yusuf: 55 | Pengelola data/dana harus amanah dan kompeten; `amanah` + hisab | Sudah ada |
| Musa kuat dan amanah | Al-Qasas: 26 | Kriteria penanggung jawab sistem pada §6 | Peta/pola |
| Nuh istiqamah membangun atas perintah Allah | Hud: 37-44 | Membangun fondasi sebelum badai; tes dan bukti sebelum publikasi | Peta/pola |
| Sulaiman bersyukur atas nikmat dan ilmu | An-Naml: 19 | Ilmu dan teknologi dikembalikan sebagai syukur, bukan kesombongan | Peta/pola |
| Yunus mengakui kesalahan dan bertobat | Al-Anbiya: 87 | `taubat()` membersihkan data; galat diakui dan diperbaiki terbuka dalam `docs/bukti.md` | Sudah ada |

## 8. Alam dan ilmu

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Iqra: bacalah dengan nama Tuhanmu; Dia mengajar dengan qalam | Al-'Alaq: 1-5 | Bahasa yang dibaca manusia; tutorial `docs/belajar.md`; dokumentasi sebagai qalam | Sudah ada |
| Tafakkur atas penciptaan langit dan bumi | Ali Imran: 190-191 | Observasi dan riset sebelum menyimpulkan; metode compare | Sudah ada |
| Langit ditinggikan dan mizan ditegakkan agar tidak melampaui batas | Ar-Rahman: 7-9 | Timbangan eksak, scheduler adil, batas sumber daya | Sudah ada |
| Jangan membuat kerusakan di bumi sesudah diperbaiki | Al-A'raf: 56 | Laa tufsidu dalam desain sistem dan kripto | Sudah ada |
| Makhluk melata dan burung adalah umat seperti manusia | Al-An'am: 38 | Kehati-hatian terhadap alam; belum ada pustaka lingkungan khusus | Peta/pola |
| Yang mengetahui tidak sama dengan yang tidak mengetahui | Az-Zumar: 9 | Belajar, tabayyun, dan bukti yang bisa dijalankan ulang | Sudah ada |
| Allah meninggikan orang beriman dan berilmu beberapa derajat | Al-Mujadilah: 11 | Pendidikan pemula dan anak-anak dalam `docs/belajar.md` | Sudah ada |
| Allah bersumpah demi qalam dan apa yang mereka tulis | Al-Qalam: 1 | Tulisan/catatan dimuliakan; `hisab.catat()` dan dokumentasi | Sudah ada |
| "Ya Tuhanku, tambahkanlah kepadaku ilmu" | Thaha: 114 | Ilmu tidak pernah tuntas; bahasa terus bertumbuh, tidak mengklaim selesai | Sudah ada |
| "Perhatikanlah apa yang ada di langit dan di bumi" | Yunus: 101 | Observasi empiris; riset sebelum menyimpulkan | Sudah ada |
| Memperhatikan unta, langit, gunung, bumi bagaimana diciptakan/ditegakkan/dihamparkan | Al-Ghasyiyah: 17-20 | Alam objek pengamatan yang sah; metode compare | Sudah ada |
| Berita dari orang fasik wajib diteliti (tabayyanu) | Al-Hujurat: 6 | `tabayyun()`; data luar `haram` sampai terverifikasi; sanad hadis sebagai verifikasi sumber | Sudah ada |
| Utang bertempo ditulis dengan penulis adil dan saksi | Al-Baqarah: 282 | `pustaka/muamalah.ones`; hisab permanen | Sudah ada |
| Metode ilmuwan Muslim: observasi, eksperimen i'tibar, verifikasi sanad, matematika eksak | Al-'Alaq: 1-5; Ali Imran: 190-191; Ar-Rahman: 7-9 | Bedah lengkap di `docs/ilmuwan.md`: Al-Khwarizmi (aljabar/algoritma), Ibn al-Haytham (eksperimen), Al-Biruni (pengukuran), Ibn Sina, Al-Ghazali, Ibn Khaldun, Maryam al-Asturlabi, Fatimah al-Fihri | Baru dibuat |

## 9. Akhirat dan hisab

| Prinsip | Rujukan | Wujud di THE ONES | Status |
|---|---|---|---|
| Setiap orang akan membaca kitab catatannya sendiri | Al-Isra: 13-14 | `hisab.catat()` dan cetakan `=== HISAB ===` di akhir program | Sudah ada |
| Kitab catatan tidak meninggalkan yang kecil maupun besar | Al-Kahfi: 49 | Jejak audit lengkap, termasuk kegagalan; hisab tetap tercetak saat program galat | Sudah ada |
| Kebaikan dan keburukan seberat zarrah akan dilihat | Az-Zalzalah: 7-8 | Pecahan eksak dan catatan kecil tidak dibuang/dibulatkan diam-diam | Sudah ada |
| Pengawas mulia mencatat apa yang dikerjakan | Al-Infitar: 10-12 | Audit trail sebagai fitur bahasa, bukan tambahan | Sudah ada |
| Kehidupan akhirat lebih baik dan lebih kekal | Al-A'la: 17 | Niat program diarahkan pada manfaat yang benar, bukan sekadar jalan | Peta/pola |

## Ringkasan wujud dalam repo

- **Fitur bahasa:** `bismillah`, `niat`, `tabayyun()`, `taubat()`,
  `halal`/`haram`, `amanah`, `hisab.catat()`, `tawakkal`, pecahan eksak.
- **Pustaka:** `pustaka/zakat.ones`, `pustaka/waris.ones`,
  `pustaka/muamalah.ones` (baru), `pustaka/ibadah.ones` (baru),
  `pustaka/matematika.ones`, `pustaka/teks.ones`.
- **Contoh:** `examples/waris.ones`, `examples/zakat.ones`,
  `examples/refrain.ones`, `examples/muamalah.ones` (baru),
  `examples/ibadah.ones` (baru), `examples/manajemen-yusuf.ones` (baru).
- **Dokumen/metode:** dokumen ini, `docs/hadits.md`,
  `docs/metode-compare.md`,
  `docs/bukti.md`, `docs/belajar.md`, `docs/sistem-komputing.md`,
  `docs/keamanan-kontrak.md`, `docs/kripto.md`.

Sari ini akan terus bertumbuh dengan tabayyun: setiap prinsip baru
yang dimasukkan harus mempunyai rujukan, wujud yang bisa dijalankan
atau diperiksa, dan batas yang dinyatakan jujur.
