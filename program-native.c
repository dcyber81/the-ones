/* Dihasilkan oleh sistem/ke-c/kompilasi.py dari refrain.ones — jangan diedit langsung. */
/* bismillah */
/* niat: mengingat nikmat dengan pengulangan */
/* surah Rahman, ayat utama -> main() */


#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Sebagian fungsi runtime mungkin tidak dipakai program tertentu;
   tandai agar -Wall tetap bersih (GCC/Clang; di kompiler lain
   makro ini kosong dan paling jauh muncul peringatan). */
#if defined(__GNUC__) || defined(__clang__)
#define TANDA_TAK_TERPAKAI __attribute__((unused))
#else
#define TANDA_TAK_TERPAKAI
#endif

/* --- hisab: catatan dikumpulkan, dicetak di akhir program --- */
static const char **hisab_catatan = NULL;
static long long hisab_jumlah = 0;
static long long hisab_kapasitas = 0;

static TANDA_TAK_TERPAKAI void hisab_cetak(void)
{
    long long i;
    if (hisab_jumlah == 0) {
        return;
    }
    printf("=== HISAB ===\n");
    for (i = 0; i < hisab_jumlah; i++) {
        printf("%lld. %s\n", i + 1, hisab_catatan[i]);
    }
}

static TANDA_TAK_TERPAKAI void galat_runtime(const char *pesan, long long baris)
{
    fprintf(stderr, "Galat baris %lld: %s\n", baris, pesan);
    hisab_cetak();
    exit(1);
}

static TANDA_TAK_TERPAKAI void hisab_catat(const char *catatan)
{
    size_t panjang = strlen(catatan) + 1;
    char *salinan = (char *)malloc(panjang);
    if (salinan == NULL) {
        galat_runtime("memori habis saat mencatat hisab", 0);
    }
    memcpy(salinan, catatan, panjang);
    if (hisab_jumlah == hisab_kapasitas) {
        long long kapasitas_baru =
            hisab_kapasitas == 0 ? 16 : hisab_kapasitas * 2;
        const char **baru = (const char **)realloc(
            hisab_catatan,
            (size_t)kapasitas_baru * sizeof(const char *));
        if (baru == NULL) {
            galat_runtime("memori habis saat mencatat hisab", 0);
        }
        hisab_catatan = baru;
        hisab_kapasitas = kapasitas_baru;
    }
    hisab_catatan[hisab_jumlah++] = salinan;
}

/* --- pecahan eksak --- */
typedef struct {
    long long pembilang;
    long long penyebut;
} Pecahan;

/* Perantara lebar untuk hasil kali silang: __int128 bila tersedia
   (GCC/Clang), supaya luapan 64-bit terdeteksi sebagai galat,
   bukan perilaku tak terdefinisi. Tanpa itu, long long biasa. */
#if defined(__SIZEOF_INT128__)
typedef __int128 Lebar;
typedef unsigned __int128 LebarTakBertanda;
#else
typedef long long Lebar;
typedef unsigned long long LebarTakBertanda;
#endif

static TANDA_TAK_TERPAKAI LebarTakBertanda magnitudo(Lebar x)
{
    return x < 0 ? (LebarTakBertanda)(-(x + 1)) + 1
                 : (LebarTakBertanda)x;
}

static TANDA_TAK_TERPAKAI LebarTakBertanda fpb(LebarTakBertanda a, LebarTakBertanda b)
{
    while (b != 0) {
        LebarTakBertanda r = a % b;
        a = b;
        b = r;
    }
    return a;
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_normalisasi(Lebar p, Lebar q, long long baris)
{
    Pecahan hasil;
    LebarTakBertanda g;
    if (q == 0) {
        galat_runtime("Pembagian dengan nol", baris);
    }
    if (q < 0) {
        p = -p;
        q = -q;
    }
    g = fpb(magnitudo(p), (LebarTakBertanda)q);
    if (g > 1) {
        p /= (Lebar)g;
        q /= (Lebar)g;
    }
    if (p > 9223372036854775807LL || p < -9223372036854775807LL - 1
            || q > 9223372036854775807LL) {
        galat_runtime("Pecahan melampaui jangkauan 64-bit", baris);
    }
    hasil.pembilang = (long long)p;
    hasil.penyebut = (long long)q;
    return hasil;
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_negasi(Pecahan a, long long baris)
{
    Pecahan hasil;
    if (a.pembilang == -9223372036854775807LL - 1) {
        galat_runtime("Pecahan melampaui jangkauan 64-bit", baris);
    }
    hasil.pembilang = -a.pembilang;
    hasil.penyebut = a.penyebut;
    return hasil;
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_tambah(Pecahan a, Pecahan b, long long baris)
{
    LebarTakBertanda g = fpb((LebarTakBertanda)a.penyebut,
                             (LebarTakBertanda)b.penyebut);
    Lebar p = (Lebar)a.pembilang * (b.penyebut / (long long)g)
            + (Lebar)b.pembilang * (a.penyebut / (long long)g);
    Lebar q = (Lebar)(a.penyebut / (long long)g) * b.penyebut;
    return pecahan_normalisasi(p, q, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_kurang(Pecahan a, Pecahan b, long long baris)
{
    return pecahan_tambah(a, pecahan_negasi(b, baris), baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_kali(Pecahan a, Pecahan b, long long baris)
{
    /* Sederhanakan silang dulu agar perantara sekecil mungkin. */
    LebarTakBertanda g1 = fpb(magnitudo(a.pembilang),
                              (LebarTakBertanda)b.penyebut);
    LebarTakBertanda g2 = fpb(magnitudo(b.pembilang),
                              (LebarTakBertanda)a.penyebut);
    Lebar p = (Lebar)(a.pembilang / (long long)g1)
            * (b.pembilang / (long long)g2);
    Lebar q = (Lebar)(a.penyebut / (long long)g2)
            * (b.penyebut / (long long)g1);
    return pecahan_normalisasi(p, q, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_bagi(Pecahan a, Pecahan b, long long baris)
{
    Pecahan kebalikan;
    if (b.pembilang == 0) {
        galat_runtime("Pembagian dengan nol", baris);
    }
    if (b.pembilang > 0) {
        kebalikan.pembilang = b.penyebut;
        kebalikan.penyebut = b.pembilang;
    } else {
        kebalikan.pembilang = -b.penyebut;
        kebalikan.penyebut = -b.pembilang;
    }
    return pecahan_kali(a, kebalikan, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_bagi_bulat(Pecahan a, Pecahan b, long long baris)
{
    /* // ala Python: lantai (floor) dari a/b. */
    Pecahan r = pecahan_bagi(a, b, baris);
    Lebar q;
    if (r.pembilang >= 0) {
        q = r.pembilang / r.penyebut;
    } else {
        q = -((-(Lebar)r.pembilang + r.penyebut - 1) / r.penyebut);
    }
    return pecahan_normalisasi(q, 1, baris);
}

static TANDA_TAK_TERPAKAI Pecahan pecahan_sisa(Pecahan a, Pecahan b, long long baris)
{
    /* % ala Python: a - (a // b) * b, tanda mengikuti pembagi. */
    Pecahan q = pecahan_bagi_bulat(a, b, baris);
    return pecahan_kurang(a, pecahan_kali(q, b, baris), baris);
}

static TANDA_TAK_TERPAKAI int pecahan_banding(Pecahan a, Pecahan b)
{
    Lebar kiri = (Lebar)a.pembilang * b.penyebut;
    Lebar kanan = (Lebar)b.pembilang * a.penyebut;
    if (kiri < kanan) {
        return -1;
    }
    if (kiri > kanan) {
        return 1;
    }
    return 0;
}

static TANDA_TAK_TERPAKAI long long pecahan_ke_bulat(Pecahan a)
{
    /* Potong ke arah nol, seperti int() di interpreter. */
    return a.pembilang / a.penyebut;
}

static TANDA_TAK_TERPAKAI void cetak_pecahan(Pecahan a)
{
    if (a.penyebut == 1) {
        printf("%lld", a.pembilang);
    } else {
        printf("%lld/%lld", a.pembilang, a.penyebut);
    }
}

/* --- teks statis: kolam buffer berputar untuk hasil teks()/gabungan.
   Teks literal dan variabel teks literal tidak memakai kolam ini. --- */
#define KOLAM_SLOT 128
#define KOLAM_UKURAN 8192
static TANDA_TAK_TERPAKAI char kolam_teks[KOLAM_SLOT][KOLAM_UKURAN];
static TANDA_TAK_TERPAKAI int kolam_berikut = 0;

static TANDA_TAK_TERPAKAI char *slot_teks(void)
{
    char *s = kolam_teks[kolam_berikut];
    kolam_berikut = (kolam_berikut + 1) % KOLAM_SLOT;
    return s;
}

static TANDA_TAK_TERPAKAI const char *teks_dari_pecahan(Pecahan a)
{
    char *s = slot_teks();
    if (a.penyebut == 1) {
        snprintf(s, KOLAM_UKURAN, "%lld", a.pembilang);
    } else {
        snprintf(s, KOLAM_UKURAN, "%lld/%lld",
                 a.pembilang, a.penyebut);
    }
    return s;
}

static TANDA_TAK_TERPAKAI const char *gabung_teks(const char *a, const char *b,
                               long long baris)
{
    static char sementara[KOLAM_UKURAN];
    char *s = slot_teks();
    /* Slot yang baru diambil bisa saja slot tertua yang masih
       ditunjuk a atau b; selamatkan isinya dulu. */
    if (s == a) {
        strcpy(sementara, a);
        a = sementara;
    } else if (s == b) {
        strcpy(sementara, b);
        b = sementara;
    }
    if (strlen(a) + strlen(b) >= KOLAM_UKURAN) {
        galat_runtime("Teks gabungan melebihi 8191 karakter", baris);
    }
    strcpy(s, a);
    strcat(s, b);
    return s;
}

static TANDA_TAK_TERPAKAI const char *v_nikmat[] = { "mata yang melihat", "telinga yang mendengar", "akal yang berpikir", "hati yang merasa", "rezeki hari ini" };
static TANDA_TAK_TERPAKAI const long long v_nikmat__panjang = 5LL;

int main(void)
{
    const char *v_n = "";
    /* nikmat = daftar teks statis (5 elemen) */
    {
        for (long long __i1 = 0; __i1 < v_nikmat__panjang; __i1++) {
            v_n = v_nikmat[__i1];
            fputs(gabung_teks("Nikmat: ", v_n, 13LL), stdout);
            putchar('\n');
            fputs("Fabiayyi ala'i rabbikuma tukadzdziban", stdout);
            putchar('\n');
        }
    }
    hisab_catat("menghitung nikmat selesai");
    hisab_cetak();
    return 0;
}
