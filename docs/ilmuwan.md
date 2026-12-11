# Ilmu dalam Al-Qur'an dan Metode Ilmuwan Muslim

Dokumen ini membedah lebih dalam fondasi ilmu dalam Al-Qur'an, lalu
melihat bagaimana para ilmuwan Muslim menjalankannya, dan apa wujudnya
di THE ONES. Ini sari dan peta desain, **bukan tafsir dan bukan
fatwa**. Klaim sejarah dibedakan: yang mapan dinyatakan mapan, yang
populer tetapi diperdebatkan dinyatakan apa adanya. Tidak ada kutipan
atau angka karangan; tahun memakai perkiraan lazim para sejarawan
(tanda "±" berarti tidak pasti).

## 1. Perintah ilmu dalam Al-Qur'an

Wahyu pertama bukan perintah berperang atau berdagang, melainkan
perintah membaca:

| Perintah/prinsip | Rujukan | Makna bagi THE ONES |
|---|---|---|
| "Iqra" — bacalah dengan nama Tuhanmu yang menciptakan; Dia mengajar manusia dengan qalam (pena), mengajarkan apa yang tidak diketahuinya | Al-'Alaq: 1–5 | Bahasa harus bisa dibaca manusia; dokumentasi dan kode adalah qalam; belajar adalah ibadah, bukan sekadar keterampilan |
| Allah bersumpah demi qalam dan apa yang mereka tulis | Al-Qalam: 1 | Tulisan dan catatan dimuliakan; `hisab.catat()` dan dokumentasi bukan tempelan |
| "Ya Tuhanku, tambahkanlah kepadaku ilmu" | Thaha: 114 | Ilmu tidak pernah selesai; bahasa dan pustakanya terus bertumbuh, tidak mengklaim tuntas |
| Allah meninggikan orang beriman dan berilmu beberapa derajat | Al-Mujadilah: 11 | Pendidikan pemula dan anak-anak (`docs/belajar.md`) adalah bagian inti, bukan fitur sampingan |
| "Apakah sama orang yang mengetahui dengan orang yang tidak mengetahui?" | Az-Zumar: 9 | Tabayyun dan bukti yang bisa dijalankan ulang membedakan tahu dari sekadar mengaku tahu |
| Tanda-tanda bagi orang yang berakal: penciptaan langit dan bumi, pergantian malam dan siang; mereka mengingat Allah sambil memikirkan penciptaan | Ali Imran: 190–191 | Tafakkur: observasi dan riset sebelum menyimpulkan; metode compare lahir dari sini |
| "Perhatikanlah apa yang ada di langit dan di bumi" | Yunus: 101 | Observasi empiris diperintahkan, bukan dilarang |
| Memperhatikan unta bagaimana diciptakan, langit bagaimana ditinggikan, gunung bagaimana ditegakkan, bumi bagaimana dihamparkan | Al-Ghasyiyah: 17–20 | Alam adalah objek pengamatan yang sah dan terbuka |
| Langit ditinggikan dan mizan (timbangan) ditegakkan agar manusia tidak melampaui batas dalam timbangan | Ar-Rahman: 7–9 | Pengukuran dan timbangan yang lurus: pecahan eksak, scheduler adil, batas sumber daya |
| Jika datang orang fasik membawa berita, telitilah (tabayyanu) agar tidak menimpakan musibah kepada kaum karena kebodohan | Al-Hujurat: 6 | `tabayyun()`: verifikasi sumber sebelum percaya; data luar berstatus `haram` sampai terverifikasi |
| Utang-piutang bertempo hendaklah ditulis, dengan penulis yang adil dan saksi | Al-Baqarah: 282 | Pencatatan tertulis sebagai perlindungan hak; `pustaka/muamalah.ones`, hisab permanen |
| "Kami akan memperlihatkan tanda-tanda Kami di segenap ufuk dan pada diri mereka sendiri" | Fushshilat: 53 | Tanda dibaca di alam dan di diri; ilmu dan iman tidak dipertentangkan |

Hadits yang masyhur tentang kewajiban menuntut ilmu diriwayatkan
Ibnu Majah; derajatnya diperdebatkan sebagian ulama hadis, jadi
dokumen ini tidak menjadikannya satu-satunya sandaran — perintah
ilmu di atas sudah cukup dari Al-Qur'an sendiri. Yang tidak
diperdebatkan: generasi pertama Muslim membangun peradaban ilmu
karena wahyunya memerintahkan membaca, menulis, mengamati, dan
menimbang dengan adil.

## 2. Metode ilmuwan Muslim → fitur THE ONES

Empat tiang metode mereka, dan wujudnya di bahasa ini:

1. **Observasi sebelum teori.** Al-Biruni mengukur, Ibn al-Haytham
   mengamati cahaya, bukan sekadar mengutip pendahulu.
   → Di THE ONES: riset dan tabayyun sebelum menyimpulkan;
   metode compare meng-diff sistem nyata lawan standar, bukan
   lawan dugaan.
2. **Eksperimen sebagai pembuktian (i'tibar).** Ibn al-Haytham
   merancang percobaan untuk menguji hipotesis, bukan hanya
   mengamati. → Di THE ONES: `bash bukti.sh` dan tes properti
   1.740 kasus acak ber-seed; klaim harus bisa dijalankan ulang
   siapa pun, dan pembuktian yang menemukan celah dicatat terbuka
   di `docs/bukti.md`.
3. **Verifikasi riwayat (sanad).** Ilmu hadis memeriksa perawi:
   siapa menyampaikan, adilkah, kuat hafalannya, bersambungkah
   jalurnya. Ini sistem verifikasi sumber yang hidup berabad-abad
   sebelum "fact-checking" modern. → Di THE ONES: `tabayyun()`,
   status `halal`/`haram` pada data, dan dokumen ini sendiri yang
   membedakan sejarah mapan dari klaim populer.
4. **Matematika eksak dan timbangan lurus.** Al-Khwarizmi
   menyelesaikan persamaan dengan pembuktian geometris; faraid
   menuntut pecahan yang tepat. → Di THE ONES: pecahan eksak
   (`1/3 + 1/6 = 1/2`, bukan desimal meleset), pustaka waris dan
   zakat, scheduler adil dengan indeks keadilan terukur.

## 3. Para ilmuwan dan warisannya

### Muhammad ibn Musa al-Khwarizmi (±780–±850)

Bekerja di Bayt al-Hikmah (Rumah Kebijaksanaan) Baghdad pada masa
Khalifah al-Ma'mun. Kitabnya *Al-Kitab al-Mukhtashar fi Hisab
al-Jabr wa'l-Muqabalah* adalah risalah sistematis pertama aljabar
sebagai disiplin tersendiri: menyelesaikan persamaan linear dan
kuadrat dengan metode "penyempurnaan" (al-jabr) dan "penyeimbangan"
(al-muqabalah), disertai justifikasi geometris. Dari judulnya lahir
kata **algebra**; dari namanya yang dilatinisasi *Algoritmi* lahir
kata **algorithm** — algoritma. Karyanya tentang angka India
memperkenalkan sistem bilangan desimal posisional ke dunia Barat
lewat terjemahan Latin abad ke-12.

Wujud di THE ONES: setiap program adalah algoritma yang dinyatakan
niatnya; `pustaka/matematika.ones` dan pecahan eksak meneruskan
tradisi hisab yang bisa dibuktikan langkah demi langkah.

### Ibn al-Haytham (965–1040), Latin: Alhazen

Dari Basra, berkarya di Kairo. *Kitab al-Manazir* (Kitab Optik,
tujuh jilid) menggabungkan geometri, anatomi mata, dan percobaan
terkontrol untuk membantah teori emisi Yunani dan membuktikan
cahaya berjalan dari benda ke mata. UNESCO menyebutnya perintis
optik modern dan pendahulu metode eksperimental: percobaan dirancang
untuk menguji hipotesis, bukan sekadar mengamati. Sikapnya yang
terkenal: pencari kebenaran tidak menaruh kepercayaan buta pada
tulisan pendahulu, melainkan memeriksa dan mengkritiknya — parafrasa
ini masyhur, redaksi persisnya berbeda antar terjemahan, jadi tidak
dikutip sebagai kata-kata verbatim di sini.

Wujud di THE ONES: suite bukti dan tes properti — hipotesis
"amanah tidak pernah berubah" diuji 300 kasus acak, bukan
dipercaya; kritik atas repo dijawab dengan perbaikan terukur,
bukan bantahan.

### Abu Rayhan al-Biruni (973–1048)

Polimatik dari Khwarizm. Ia mengukur jari-jari Bumi dengan metode
trigonometri dari satu bukit dekat Nandana (Pakistan sekarang):
mengukur tinggi bukit, lalu sudut tunduk horizon dari puncaknya.
Hasilnya, setelah dikonversi dari satuan zamannya, sekitar
6.340 km — dekat dengan nilai modern ±6.371 km. Catatan jujur
para sejarawan: panjang hasta persisnya tidak pasti dan refraksi
atmosfer tidak bisa ia koreksi, jadi kedekatan angkanya sebagian
keberuntungan; yang brilian dan mapan adalah **metodenya**.
*Al-Qanun al-Mas'udi* adalah ensiklopedia astronominya; bukunya
tentang India adalah kajian lintas budaya yang adil pada zamannya.
Ia juga memakai trigonometri bola untuk menentukan arah kiblat
secara eksak.

Wujud di THE ONES: pengukuran yang dinyatakan batasnya —
`pustaka/hijriah.ones` (hisab urfi tabular, dinyatakan bisa
selisih 1–2 hari dari rukyat), indeks keadilan scheduler, dan
kebiasaan menulis angka beserta ketidakpastiannya.

### Ibn Sina (980–1037), Latin: Avicenna

*Al-Qanun fi al-Thibb* (Canon of Medicine) menjadi rujukan
kedokteran di Eropa selama berabad-abad; ia juga menulis logika
dan filsafat secara sistematis. Warisan metodenya: pengetahuan
disusun sebagai sistem yang runtut dan bisa diajarkan.

Wujud di THE ONES: `SPEC.md` sebagai spesifikasi runtut dan
tutorial bertahap `docs/belajar.md` — ilmu yang disusun agar bisa
diwariskan, bukan disimpan sendiri.

### Al-Ghazali (1058–1111)

Menghidupkan kembali ilmu agama dengan *Ihya' Ulumuddin* dan
menjadikan logika (manthiq) alat yang sah dalam ushul fikih,
sambil mengkritik filsafat yang melampaui batasnya. Pelajarannya:
akal dipakai penuh, tetapi tahu batasnya; ilmu tanpa akhlak
berbahaya.

Wujud di THE ONES: bahasa yang punya kompas — `niat` wajib,
`amanah` ditegakkan, dan pengakuan terbuka atas batas
(`docs/keterbatasan.md`).

### Ibn Khaldun (1332–1406)

*Muqaddimah* meletakkan dasar ilmu masyarakat: mengamati pola
bangkit-runtuhnya peradaban dari data sejarah, bukan dari angan.
Ia menekankan verifikasi berita sejarah — banyak riwayat gugur
karena mustahil secara keadaan masyarakat.

Wujud di THE ONES: metode compare dan hisab — sistem dinilai dari
catatan dan perilakunya yang teramati, bukan dari klaimnya.

### Maryam al-Asturlabi (al-'Ijliya), abad ke-10

Pembuat astrolab di Aleppo; astrolab adalah instrumen astronomi
untuk menentukan posisi benda langit, waktu, dan arah. Catatan
tentang hidupnya terbatas — sumbernya sedikit dan sebagian
berupa tradisi belakangan — jadi dokumen ini tidak mengarang
detail biografinya. Yang mapan: perempuan Muslim berkarya dalam
instrumen sains presisi pada abad ke-10, dan namanya terabadikan
pada asteroid 7060 Al-'Ijliya.

Wujud di THE ONES: instrumen yang presisi dan bisa dipakai orang
lain — REPL, formatter, pemeriksa statis, VM satu berkas.

### Fatimah al-Fihri (abad ke-9)

Menurut kronik Ibn Abi Zar' (ditulis awal abad ke-14, empat abad
sesudahnya — karena itu sejarawan berhati-hati), Fatimah binti
Muhammad al-Fihri mewakafkan warisannya untuk membangun masjid
al-Qarawiyyin di Fez, dimulai 245 H/859 M; saudarinya Maryam
membangun masjid al-Andalusiyyin. Al-Qarawiyyin tumbuh menjadi
pusat ilmu besar (Al-Qur'an, hadis, fikih, bahasa, logika, lalu
matematika dan astronomi). UNESCO dan Guinness lazim dikutip
menyebutnya lembaga pendidikan tinggi tertua yang terus beroperasi;
sejarawan lain mencatat "universitas" dalam arti korporasi hukum
Eropa adalah bentuk berbeda, dan al-Qarawiyyin menjadi universitas
modern pada 1963. Pernyataan yang akurat: salah satu pusat ilmu
Islam tertua yang masih hidup, didirikan dengan wakaf seorang
perempuan.

Wujud di THE ONES: ilmu sebagai wakaf — repo publik berlisensi
MIT, tutorial gratis untuk pemula dan anak-anak, agar manfaatnya
mengalir lebih lama dari pembuatnya.

## 4. Kesimpulan metode

Al-Qur'an memerintahkan membaca, menulis, mengamati, memverifikasi,
dan menimbang dengan adil. Para ilmuwan Muslim menjalankannya
menjadi aljabar, optik eksperimental, geodesi, kedokteran
sistematis, logika, ilmu masyarakat, instrumen presisi, dan wakaf
pendidikan. THE ONES meneruskan garis itu dalam bentuk bahasa
pemrograman: `tabayyun` sebelum percaya, pecahan eksak dalam
timbangan, `hisab` yang tercatat, bukti yang bisa dijalankan
ulang, dan pengakuan jujur atas batas — karena standar
pembandingnya adalah Al-Qur'an yang sempurna, bukan bahasa lain.
