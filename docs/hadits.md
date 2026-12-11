# Hadits dalam THE ONES — implementasi contoh resmi

Dokumen ini menjelaskan fungsi hadits dalam desain bahasa THE ONES:
di mana Al-Qur'an berhenti menyebut rincian, di situlah hadits
menjelaskan cara mengamalkannya, dan THE ONES mengikuti pola yang sama.

**Batas yang jujur:** dokumen ini bukan tafsir, bukan syarah hadits,
dan bukan fatwa. Ia mencatat dari mana angka dan rincian dalam
pustaka THE ONES berasal supaya bisa ditabayyun. Rujukan hadits di
sini menyebut kitab dan perawi masyhurnya (mis. Bukhari, Muslim,
Abu Dawud) tanpa nomor hadits, karena penomoran berbeda antar-edisi
dan nomor yang tidak terverifikasi tidak boleh dikarang. Perkara
ibadah dan muamalah yang sungguhan tetap ditanyakan kepada ulama dan
ahli ilmu, bukan diputuskan oleh dokumen atau program ini.

## 1. Al-Qur'an spesifikasi, hadits implementasi contoh resmi

Analogi desainnya begini:

- **Al-Qur'an adalah spesifikasinya** — perintah, prinsip, dan
  batasnya. Shalat wajib pada waktunya (An-Nisa: 103), zakat wajib
  ditunaikan (Al-Baqarah: 43; At-Taubah: 103), puasa Ramadan wajib
  (Al-Baqarah: 183-185).
- **Hadits adalah implementasi contoh resminya** — penjelasan dan
  praktik Rasulullah ﷺ atas spesifikasi itu: berapa rakaat tiap
  shalat, berapa nisab dan kadar zakat, berapa kadar zakat fitrah.

Dasar mengikuti contoh itu sendiri ada di Al-Qur'an. Allah berfirman
dalam Al-Hasyr: 7, yang maknanya: apa yang diberikan Rasul kepadamu
maka terimalah, dan apa yang dilarangnya bagimu maka tinggalkanlah.
Ayat itu turun dalam konteks harta fai', dan para ulama memakainya
juga sebagai dalil umum kewajiban mengikuti sunnah; dokumen ini
mencatat konteks itu apa adanya, bukan mengklaim ayat itu hanya
tentang satu perkara. Penjelasan Nabi atas Al-Qur'an juga disebut
pada An-Nahl: 44: Al-Qur'an diturunkan kepadanya agar ia menerangkan
kepada manusia apa yang diturunkan kepada mereka.

Dalam bahasa pemrograman, spesifikasi tanpa implementasi contoh
menyisakan tafsir yang berbeda-beda di tiap pelaksana. THE ONES
meniru pola yang sama: `SPEC.md` adalah spesifikasinya, dan
implementasi self-host `selfhost/theones.ones` adalah contoh resmi
yang menunjukkan maksud spesifikasi itu. Analogi ini alat berpikir
untuk desain bahasa — bukan menyamakan kedudukan dokumen manusia
dengan Al-Qur'an dan hadits.

## 2. Sanad adalah tabayyun sumber

Hadits tidak diterima hanya karena bunyinya bagus. Ia ditelusur
**sanad**-nya: rantai perawi yang menyampaikan, dari perawi terakhir
sampai kepada Rasulullah ﷺ, dan diperiksa **matan**-nya (isi
riwayatnya). Ilmu hadits memeriksa apakah rantai itu bersambung,
apakah perawinya adil dan kuat hafalan, dan apakah isinya menyelisihi
riwayat yang lebih kuat atau mengandung cacat tersembunyi.

Itu adalah tabayyun (Al-Hujurat: 6) yang dilembagakan: kabar diperiksa
sumbernya sebelum dipercaya dan disebarkan. Padanan desainnya di
THE ONES:

| Ilmu hadits | Padanan desain THE ONES |
|---|---|
| Sanad (rantai perawi) | Provenans data: dari mana data datang, lewat siapa, apakah rantainya utuh |
| Perawi adil dan dhabit (kuat hafalan) | Sumber yang dikenal jujur dan akurat; bukan sekadar mengaku |
| Matan diperiksa | Isi data divalidasi, bukan hanya asal-usulnya |
| Riwayat tanpa sanad jelas tidak dijadikan pegangan | Data luar berstatus `haram` sampai `tabayyun()` dan `taubat()` |

Batas analoginya: pemeriksaan sanad adalah disiplin ilmu dengan
kaidahnya sendiri; `tabayyun()` di THE ONES hanya memeriksa status
verifikasi data di dalam program. Yang ditiru adalah sikapnya —
periksa sumber sebelum percaya — bukan klaim bahwa program ini
melakukan penilaian hadits.

## 3. Derajat hadits dan status halal/haram

Para ulama hadits menilai riwayat, antara lain:

- **Sahih** — sanad bersambung, perawi adil dan kuat hafalan, tidak
  menyelisihi riwayat yang lebih kuat (syadz), dan tidak ada cacat
  tersembunyi ('illah).
- **Hasan** — memenuhi syarat sahih tetapi kekuatan hafalan sebagian
  perawinya lebih ringan.
- **Daif** — tidak memenuhi satu atau lebih syarat penerimaan;
  sebabnya bermacam-macam, dari sanad terputus sampai perawi lemah.
  Daif tidak sama dengan palsu; hadits palsu (maudhu') adalah
  kategori tersendiri, yaitu riwayat yang dibuat-buat atas nama Nabi.

THE ONES memetakan derajat itu ke status taint `halal`/`haram`
**sebagai analogi desain, bukan sebagai hukum hadits**:

| Derajat | Analogi status di THE ONES |
|---|---|
| Sahih | Terverifikasi: boleh mengalir sebagai `halal` |
| Hasan | Terverifikasi dengan catatan: dalam sistem biner THE ONES ia belum `halal` penuh — ditahan sebagai `haram` sampai ada penguat/tabayyun konteks, persis karena ada catatan pada kekuatannya |
| Daif | `haram` sampai tabayyun: tidak boleh mengalir ke `ucap()`, `amanah: halal`, atau `hisab.catat()` sebelum diperiksa dan dibersihkan |

Tiga batas yang harus dinyatakan jujur:

1. Status `haram` pada data artinya "belum terverifikasi", bukan
   vonis bahwa data itu haram secara syariat; begitu pula hadits
   daif bukan otomatis haram diamalkan dalam semua keadaan — itu
   pembahasan ulama, di luar dokumen ini.
2. Hadits sahih tidak membuat data teknis otomatis aman, dan data
   yang lolos `taubat()` tidak menjadi "sahih". Analogi berhenti di
   pola verifikasinya.
3. THE ONES tidak menilai derajat hadits apa pun. Derajat yang
   disebut di repo ini mengikuti penilaian masyhur para ulama;
   bila derajat suatu riwayat diperbincangkan, itu dinyatakan,
   bukan disembunyikan.

## 4. Contoh: rincian yang datang dari hadits

### Jumlah rakaat shalat

Al-Qur'an memerintahkan shalat dan menyebut waktunya (antara lain
An-Nisa: 103), tetapi jumlah rakaat tiap shalat tidak disebut di
Al-Qur'an. Rinciannya dari sunnah: Subuh 2, Dzuhur 4, Ashar 4,
Maghrib 3, Isya 4 — antara lain dari riwayat Bukhari-Muslim dari
Aisyah tentang penetapan rakaat shalat, dan perintah "shalatlah
sebagaimana kalian melihatku shalat" riwayat Bukhari dari Malik bin
al-Huwairits. Itulah yang dimodelkan `rakaat_shalat()` dan
`total_rakaat_fardhu()` di `pustaka/ibadah.ones`.

### Nisab dan kadar zakat

Al-Qur'an memerintahkan zakat (Al-Baqarah: 43; At-Taubah: 103);
nisab dan kadarnya dari hadits:

- **Zakat mal 1/40** (rubu' al-'usyur): surat Abu Bakar kepada Anas
  tentang zakat, riwayat Bukhari dalam Kitab Zakat.
- **Nisab emas 20 dinar**, zakatnya setengah dinar: riwayat Abu Dawud
  dan Tirmidzi dari Ali bin Abi Thalib. Angka **85 gram** yang dipakai
  model adalah konversi masyhur 20 dinar ke gram, bukan bunyi teks
  hadits.
- **Zakat pertanian 1/10** untuk yang diairi hujan/sungai dan **1/20**
  untuk yang diairi dengan usaha (disiram/ditimbakan): riwayat
  Bukhari dari Ibnu Umar.
- **Nisab pertanian 5 wasaq**: "tidak ada zakat pada yang kurang dari
  lima wasaq", riwayat Bukhari-Muslim dari Abu Sa'id al-Khudri.
  Angka **±653 kg** dalam model adalah konversi 5 wasaq yang masyhur
  dipakai di Indonesia; hasil konversi wasaq ke kilogram bergantung
  jenis hasil dan takaran setempat, jadi angka itu parameter model,
  bukan teks hadits.
- **Zakat fitrah 1 sha'** per jiwa (kurma, gandum, dan makanan pokok
  yang disebut riwayat): riwayat Bukhari-Muslim dari Ibnu Umar.
  Angka **5/2 kg** dalam model adalah konversi 1 sha' ke kilogram
  yang masyhur dipakai, bukan bunyi teks hadits.

Haul, jenis harta yang wajib zakat, dan perbedaan pendapat mazhab
atas rincian-rincian itu berada di luar model sederhana
`pustaka/zakat.ones`. Model itu alat belajar dengan pecahan eksak,
bukan fatwa zakat.

### Niat

`niat` wajib di awal program mengikuti hadits "sesungguhnya amal itu
tergantung niatnya, dan setiap orang mendapatkan sesuai niatnya",
riwayat Bukhari-Muslim dari Umar bin Khattab. Al-Bayyinah: 5
memerintahkan ikhlas dalam beribadah; hadits inilah yang menyebut
niatnya secara eksplisit.

## 5. Aturan mengutip hadits di repo ini

1. Sebut kitab dan perawi masyhurnya; jangan mengarang nomor hadits.
2. Bedakan bunyi teks hadits dari konversi/model (dinar → gram,
   wasaq/sha' → kilogram, tahun qamariah → hari).
3. Bila derajat atau pemahamannya diperbincangkan ulama, nyatakan itu.
4. Materi fiqh selalu disertai batas cakupan dan keterangan bukan
   fatwa/tafsir.
5. Analogi desain (spesifikasi/implementasi, sanad/provenans,
   derajat/status halal-haram) dinyatakan sebagai analogi, lengkap
   dengan batasnya.
