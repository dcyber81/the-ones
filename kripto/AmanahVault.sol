// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title AmanahVault — vault amanah referensi THE ONES
/// @notice Implementasi referensi aturan vault amanah THE ONES
///         (lihat kripto/vault.ones dan docs/kripto.md):
///         titipan hanya keluar ke pemiliknya, setoran asing
///         dikarantina sampai tabayyun, zakat 1/40 eksak,
///         waris pecahan tetap An-Nisa, dan setiap perubahan
///         keadaan tercatat sebagai event (hisab).
/// @dev    MODEL REFERENSI/JEMBATAN SAJA — Solidity di sini hanya
///         pembanding; jalur utama THE ONES adalah vault.ones dan
///         bytecode langsung (kripto/evm/); belum diaudit,
///         TIDAK di-deploy ke mana pun, jangan untuk dana
///         sungguhan. Bukan fatwa dan bukan klaim "sesuai syariah":
///         kesempurnaan milik Al-Qur'an, implementasi ini usaha
///         manusia yang bisa keliru; perkara sungguhan konsultasi
///         ulama/amil dan ahli faraidh. Desain tanpa riba, gharar,
///         judi/maysir, yield janji, undian, atau leverage.
///         Tidak ada admin, tidak ada pause, tidak ada upgrade,
///         dan tidak ada fungsi drain/sweep: secara desain tidak
///         ada jalan bagi siapa pun mengambil titipan orang lain.
///         Amil hanya bisa (a) melepas karantina ke saldo bersih
///         pemiliknya setelah tabayyun (QS. Al-Hujurat 49:6) dan
///         (b) menyatakan wafat dengan hash bukti; amil tidak
///         pernah menerima titipan selain zakat, dan zakat itu
///         pun bukan hak pribadi amil semata — amil satu dari
///         asnaf penerima zakat (QS. At-Taubah 9:60), penyaluran
///         ke asnaf lain di luar model ini.
contract AmanahVault {
    /// @notice Penerima zakat + pihak tabayyun. Ditetapkan sekali
    ///         saat deploy (amanah: tidak bisa diubah).
    address public immutable amil;

    uint256 public constant NISAB_GRAM_EMAS = 85;
    /// @notice Pendekatan model: 365 hari. Haul zakat umumnya
    ///         dihitung satu tahun qamariyah (sekitar 354 hari);
    ///         angka ini penyederhanaan referensi, bukan ketetapan
    ///         fikih — jangan jadikan patokan kewajiban sungguhan.
    uint256 public constant HAUL = 365 days;

    struct AhliWaris {
        address istri;
        address ibu;
        address anakLaki;
        bool terdaftar;
    }

    struct Akun {
        uint256 saldoBersih;
        uint256 saldoKarantina;
        uint256 awalHaul;
        bool terdaftar;
        bool wafat;
        AhliWaris ahliWaris;
    }

    mapping(address => Akun) public akun;

    bool private _terkunci;

    // --- Hisab: event untuk SETIAP perubahan keadaan ---
    event AkunDibuka(address indexed pemilik);
    event SetorBersih(address indexed pemilik, uint256 jumlah, string niat);
    event SetorAsingKarantina(
        address indexed pengirim, address indexed penerima, uint256 jumlah
    );
    event KarantinaDilepas(
        address indexed penerima, uint256 jumlah, bytes32 hashBukti
    );
    event Tarik(address indexed pemilik, uint256 jumlah, string niat);
    event ZakatDitunaikan(address indexed pemilik, uint256 jumlah);
    event AhliWarisTerdaftar(
        address indexed pemilik, address istri, address ibu, address anakLaki
    );
    event WafatDinyatakan(address indexed pemilik, bytes32 hashBukti);
    event WarisTerbagi(
        address indexed pemilik,
        uint256 harta,
        uint256 bagianIstri,
        uint256 bagianIbu,
        uint256 bagianAnakLaki
    );

    error BukanAmil();
    error AkunBelumTerdaftar();
    error AkunSudahWafat();
    error JumlahNol();
    error SaldoTidakCukup();
    error KarantinaKosong();
    error BelumNisabAtauHaul();
    error AhliWarisBelumTerdaftar();
    error BelumDinyatakanWafat();
    error TransferGagal();
    error MasukLangsungDitolak();
    error Reentransi();

    modifier hanyaAmil() {
        if (msg.sender != amil) revert BukanAmil();
        _;
    }

    modifier antiReentransi() {
        if (_terkunci) revert Reentransi();
        _terkunci = true;
        _;
        _terkunci = false;
    }

    constructor(address amil_) {
        require(amil_ != address(0), "amil nol");
        amil = amil_;
    }

    /// @notice Dana yang masuk tanpa catatan ditolak (hisab):
    ///         gunakan setorBersih / setorAsing agar tercatat.
    receive() external payable {
        revert MasukLangsungDitolak();
    }

    fallback() external payable {
        revert MasukLangsungDitolak();
    }

    function bukaAkun() external {
        Akun storage a = akun[msg.sender];
        if (!a.terdaftar) {
            a.terdaftar = true;
            a.awalHaul = block.timestamp;
            emit AkunDibuka(msg.sender);
        }
    }

    /// @notice Setor ke saldo bersih sendiri. Niat dinyatakan
    ///         on-chain: yang tampil = yang dieksekusi.
    function setorBersih(string calldata niat) external payable {
        if (msg.value == 0) revert JumlahNol();
        Akun storage a = akun[msg.sender];
        if (a.wafat) revert AkunSudahWafat();
        if (!a.terdaftar) {
            a.terdaftar = true;
            a.awalHaul = block.timestamp;
            emit AkunDibuka(msg.sender);
        }
        a.saldoBersih += msg.value;
        emit SetorBersih(msg.sender, msg.value, niat);
    }

    /// @notice Setoran dari pihak lain TIDAK masuk saldo bersih:
    ///         dikarantina sampai tabayyun. Dana asing tidak
    ///         pernah bercampur dengan titipan bersih.
    function setorAsing(address penerima) external payable {
        if (msg.value == 0) revert JumlahNol();
        Akun storage a = akun[penerima];
        if (a.wafat) revert AkunSudahWafat();
        a.saldoKarantina += msg.value;
        emit SetorAsingKarantina(msg.sender, penerima, msg.value);
    }

    /// @notice Tabayyun selesai: amil melepas karantina ke saldo
    ///         bersih PEMILIKNYA (bukan ke amil). Hash bukti
    ///         pemeriksaan tercatat permanen di hisab.
    function lepasKarantina(address penerima, bytes32 hashBukti)
        external
        hanyaAmil
    {
        Akun storage a = akun[penerima];
        uint256 jumlah = a.saldoKarantina;
        if (jumlah == 0) revert KarantinaKosong();
        a.saldoKarantina = 0;
        if (!a.terdaftar) {
            a.terdaftar = true;
            a.awalHaul = block.timestamp;
            emit AkunDibuka(penerima);
        }
        a.saldoBersih += jumlah;
        emit KarantinaDilepas(penerima, jumlah, hashBukti);
    }

    /// @notice Penarikan hanya dari saldo bersih sendiri, hanya
    ///         oleh pemilik amanah itu sendiri. Tidak ada fungsi
    ///         menarik titipan orang lain — secara desain.
    function tarik(uint256 jumlah, string calldata niat)
        external
        antiReentransi
    {
        if (jumlah == 0) revert JumlahNol();
        Akun storage a = akun[msg.sender];
        if (!a.terdaftar) revert AkunBelumTerdaftar();
        if (a.wafat) revert AkunSudahWafat();
        if (jumlah > a.saldoBersih) revert SaldoTidakCukup();
        a.saldoBersih -= jumlah;
        emit Tarik(msg.sender, jumlah, niat);
        (bool ok, ) = msg.sender.call{value: jumlah}("");
        if (!ok) revert TransferGagal();
    }

    /// @notice Zakat mal 1/40 (matematika integer eksak; sisa
    ///         pembagian tetap milik pemilik) bila saldo mencapai
    ///         nisab 85 gram emas dan haul genap menurut pendekatan
    ///         HAUL di atas. Model hanya memeriksa saldo saat ini
    ///         dan awal haul, bukan keberlangsungan nisab sepanjang
    ///         haul dan bukan harta lain pemilik di luar vault.
    ///         Hanya pemilik yang menunaikan dari titipannya
    ///         sendiri. Bukan fatwa zakat kripto/ETH.
    /// @param hargaEmasPerGram harga emas per gram dalam wei,
    ///        dinyatakan pemanggil (oracle adalah urusan tabayyun
    ///        di luar model referensi ini).
    function tunaikanZakat(uint256 hargaEmasPerGram)
        external
        antiReentransi
    {
        Akun storage a = akun[msg.sender];
        if (!a.terdaftar) revert AkunBelumTerdaftar();
        if (a.wafat) revert AkunSudahWafat();
        uint256 nisab = NISAB_GRAM_EMAS * hargaEmasPerGram;
        if (a.saldoBersih < nisab || block.timestamp < a.awalHaul + HAUL) {
            revert BelumNisabAtauHaul();
        }
        uint256 zakat = a.saldoBersih / 40;
        a.saldoBersih -= zakat;
        a.awalHaul = block.timestamp;
        emit ZakatDitunaikan(msg.sender, zakat);
        (bool ok, ) = amil.call{value: zakat}("");
        if (!ok) revert TransferGagal();
    }

    /// @notice Pemilik mendaftarkan ahli warisnya selagi hidup.
    ///         Cakupan model sederhana (istri, ibu, satu anak
    ///         laki-laki) mengikuti pustaka waris THE ONES;
    ///         perkara sungguhan konsultasikan ahli faraidh.
    function daftarAhliWaris(address istri, address ibu, address anakLaki)
        external
    {
        Akun storage a = akun[msg.sender];
        if (!a.terdaftar) revert AkunBelumTerdaftar();
        if (a.wafat) revert AkunSudahWafat();
        a.ahliWaris = AhliWaris(istri, ibu, anakLaki, true);
        emit AhliWarisTerdaftar(msg.sender, istri, ibu, anakLaki);
    }

    /// @notice Amil menyatakan wafat dengan hash bukti (mis.
    ///         dokumen resmi). Setelah ini akun terkunci dari
    ///         setor/tarik; hanya pembagian waris yang berjalan.
    function nyatakanWafat(address pemilik, bytes32 hashBukti)
        external
        hanyaAmil
    {
        Akun storage a = akun[pemilik];
        if (!a.terdaftar) revert AkunBelumTerdaftar();
        a.wafat = true;
        emit WafatDinyatakan(pemilik, hashBukti);
    }

    /// @notice Pembagian waris model sederhana An-Nisa 4:11-12,
    ///         dapat dieksekusi siapa pun karena tidak ada diskresi
    ///         di dalam model: ada anak laki-laki -> istri 1/8
    ///         (4:12, karena ada anak), ibu 1/6 (4:11, karena ada
    ///         anak), anak laki-laki sisa. Tanpa anak laki-laki
    ///         istri 1/4 (4:12), tetapi sisa ke ibu di cabang itu
    ///         adalah PENYEDERHANAAN model (semacam radd), BUKAN
    ///         bagian tetap ibu — bagian tetap ibu tanpa anak
    ///         adalah 1/3 (4:11, bila tanpa saudara). Model belum
    ///         menangani utang/wasiat (yang menurut 4:11-12 harus
    ///         diselesaikan sebelum waris), 'aul, radd penuh,
    ///         ayah, anak perempuan, saudara, kakek/nenek. Saldo
    ///         karantina ikut dihitung sebagai harta di model ini
    ///         padahal sumbernya belum tentu lolos tabayyun —
    ///         keterbatasan yang harus diputuskan ahli faraidh
    ///         sebelum pemakaian apa pun. Sisa pembagian integer
    ///         diberikan ke penerima sisa agar total = harta
    ///         persis (timbangan lurus, tidak ada dana nyangkut).
    ///         Bukan fatwa waris.
    function bagiWaris(address pemilik) external antiReentransi {
        Akun storage a = akun[pemilik];
        if (!a.wafat) revert BelumDinyatakanWafat();
        if (!a.ahliWaris.terdaftar) revert AhliWarisBelumTerdaftar();
        uint256 harta = a.saldoBersih + a.saldoKarantina;
        a.saldoBersih = 0;
        a.saldoKarantina = 0;

        AhliWaris memory w = a.ahliWaris;
        uint256 bagianIstri;
        uint256 bagianIbu;
        uint256 bagianAnakLaki;
        if (w.anakLaki != address(0)) {
            if (w.istri != address(0)) bagianIstri = harta / 8;
            if (w.ibu != address(0)) bagianIbu = harta / 6;
            bagianAnakLaki = harta - bagianIstri - bagianIbu;
        } else {
            if (w.istri != address(0)) bagianIstri = harta / 4;
            if (w.ibu != address(0)) {
                bagianIbu = harta - bagianIstri;
            } else {
                bagianIstri = harta;
            }
        }
        emit WarisTerbagi(
            pemilik, harta, bagianIstri, bagianIbu, bagianAnakLaki
        );
        if (bagianIstri > 0) _kirim(w.istri, bagianIstri);
        if (bagianIbu > 0) _kirim(w.ibu, bagianIbu);
        if (bagianAnakLaki > 0) _kirim(w.anakLaki, bagianAnakLaki);
    }

    function _kirim(address tujuan, uint256 jumlah) private {
        (bool ok, ) = tujuan.call{value: jumlah}("");
        if (!ok) revert TransferGagal();
    }
}
