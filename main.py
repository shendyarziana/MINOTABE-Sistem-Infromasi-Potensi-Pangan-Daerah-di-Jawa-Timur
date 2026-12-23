from services import UserService, ProduksiService, SimpananService
from utils import Database, format_angka
import pymysql


db = Database()
user_service = UserService(db)
produksi_service = ProduksiService(db)
simpanan_service = SimpananService(db)


def garis():
    print("-" * 75)


def judul(teks):
    print("\n" + "=" * 75)
    print(teks.center(75))
    print("=" * 75)


def input_pilihan(pesan, batas):
    while True:
        nilai = input(pesan).strip()
        if nilai.isdigit() and 1 <= int(nilai) <= batas:
            return int(nilai)
        print("Pilihan tidak valid. Silakan pilih nomor yang tersedia.")


def tampilkan_daftar_produksi(daftar):
    if not daftar:
        print("\nData produksi tidak ditemukan.")
        return

    print()
    print(f"{'NO':<5} {'KOMODITAS':<23} {'WILAYAH':<20} {'TAHUN':<8} {'JUMLAH':>13} {'SATUAN':<10}")
    garis()
    for nomor, p in enumerate(daftar, start=1):
        print(
            f"{nomor:<5} {p.komoditas.nama:<23.23} {p.wilayah.nama:<20.20} "
            f"{p.tahun:<8} {format_angka(p.jumlah):>13} {p.komoditas.satuan():<10}"
        )


def pilih_data_produksi(daftar, pesan="Pilih nomor data yang ingin dibuka: "):
    if not daftar:
        print("Tidak ada data yang dapat dipilih.")
        return None

    tampilkan_daftar_produksi(daftar)
    print("\n0. Kembali")
    while True:
        pilihan = input(pesan).strip()
        if pilihan == "0":
            return None
        if pilihan.isdigit() and 1 <= int(pilihan) <= len(daftar):
            return daftar[int(pilihan) - 1]
        print(f"Masukkan nomor 1 sampai {len(daftar)}, atau 0 untuk kembali.")


def login_register():
    while True:
        judul("MINOTABE - SELAMAT DATANG")
        print("1. Login")
        print("2. Register")
        print("0. Keluar")
        pilihan = input("\nPilih menu: ").strip()

        if pilihan == "1":
            email = input("Email    : ")
            password = input("Password : ")
            user = user_service.login(email, password)
            if user:
                print(f"\nSelamat datang, {user.nama}!")
                return user
            print("\nEmail atau password tidak sesuai.")

        elif pilihan == "2":
            nama = input("Nama     : ")
            email = input("Email    : ")
            password = input("Password : ")
            konfirmasi_password = input("Ulangi password: ")
            try:
                user_service.daftar(nama, email, password, konfirmasi_password)
                print("\nAkun berhasil dibuat. Silakan login.")
            except ValueError as error:
                print("\nPendaftaran gagal:", error)

        elif pilihan == "0":
            return None
        else:
            print("Pilihan tidak tersedia.")


def menu_dashboard():
    tahun_tersedia = produksi_service.semua_tahun()
    if not tahun_tersedia:
        print("Data produksi belum tersedia.")
        return

    print("\nTahun data yang tersedia:", ", ".join(map(str, tahun_tersedia)))
    tahun_teks = input("Pilih tahun: ").strip()
    if not tahun_teks.isdigit() or int(tahun_teks) not in tahun_tersedia:
        print("Tahun tidak tersedia.")
        return

    tahun = int(tahun_teks)
    dashboard = produksi_service.dashboard(tahun)

    judul(f"DASHBOARD PRODUKSI PANGAN - {tahun}")
    print("Jumlah komoditas  :", dashboard.jumlah_komoditas())
    print("Wilayah penghasil :", dashboard.jumlah_wilayah())
    print("Total produksi    :", format_angka(dashboard.total_produksi()), "ton")

    print("\nProduksi berdasarkan kategori:")
    for kategori, jumlah in dashboard.per_kategori():
        print(f"- {kategori}: {format_angka(jumlah)} ton")

    print("\nWilayah dengan produksi terbesar:")
    for nama, jumlah in dashboard.wilayah_terbesar(5):
        print(f"- {nama}: {format_angka(jumlah)} ton")


def menu_informasi_produksi():
    daftar = produksi_service.cari()
    if not daftar:
        print("Data produksi belum tersedia.")
        return

    batas_tampil = 30
    tampilkan_daftar_produksi(daftar[:batas_tampil])
    print(f"\nMenampilkan {min(len(daftar), batas_tampil)} dari {len(daftar)} data produksi.")
    print("Gunakan menu Search atau Filter Data untuk menemukan data tertentu.")


def menu_detail_produksi():
    judul("DETAIL PRODUKSI")
    kata = input("Cari komoditas atau wilayah (kosongkan untuk semua): ").strip()
    tahun_teks = input("Tahun produksi (kosongkan untuk semua): ").strip()

    if tahun_teks and not tahun_teks.isdigit():
        print("Tahun harus berupa angka.")
        return

    daftar = produksi_service.cari(kata=kata, tahun=int(tahun_teks) if tahun_teks else None)
    if not daftar:
        print("Data produksi tidak ditemukan.")
        return

    produksi = pilih_data_produksi(daftar, "Pilih nomor data untuk melihat detail: ")
    if produksi is None:
        return

    judul("RINCIAN DATA PRODUKSI")
    print("Komoditas :", produksi.komoditas.nama)
    print("Kategori  :", produksi.komoditas.kategori)
    print("Jenis     :", produksi.komoditas.jenis())
    print("Wilayah   :", produksi.wilayah.nama)
    print("Tahun     :", produksi.tahun)
    print("Jumlah    :", format_angka(produksi.jumlah), produksi.komoditas.satuan())
    print("Setara    :", format_angka(produksi.jumlah_ton()), "ton")
    print("Status    :", produksi.status)

    print("\nRiwayat produksi pada komoditas dan wilayah yang sama:")
    riwayat = produksi_service.riwayat(produksi)
    for data in riwayat:
        penanda = "  <- data yang dipilih" if data.id == produksi.id else ""
        print(f"- {data.tahun}: {format_angka(data.jumlah)} {data.komoditas.satuan()}{penanda}")


def menu_pencarian():
    judul("PENCARIAN PRODUKSI PANGAN")
    kata = input("Masukkan nama komoditas atau wilayah: ").strip()
    tahun_teks = input("Tahun produksi (kosongkan jika semua): ").strip()

    if tahun_teks and not tahun_teks.isdigit():
        print("Tahun harus berupa angka.")
        return

    hasil = produksi_service.cari(kata=kata, tahun=int(tahun_teks) if tahun_teks else None)
    tampilkan_daftar_produksi(hasil)
    print(f"\nDitemukan {len(hasil)} data produksi.")


def menu_filter():
    judul("FILTER DATA PRODUKSI")
    komoditas = produksi_service.semua_komoditas()
    wilayah = produksi_service.semua_wilayah()
    tahun = produksi_service.semua_tahun()

    print("\nDaftar kategori komoditas:")
    kategori = sorted({k.kategori for k in komoditas})
    for nomor, nama in enumerate(kategori, start=1):
        print(f"{nomor}. {nama}")
    print("0. Semua kategori")
    pilihan_kategori = input("Pilih kategori: ").strip()
    if pilihan_kategori == "0" or pilihan_kategori == "":
        komoditas_pilihan = komoditas
    elif pilihan_kategori.isdigit() and 1 <= int(pilihan_kategori) <= len(kategori):
        nama_kategori = kategori[int(pilihan_kategori) - 1]
        komoditas_pilihan = [k for k in komoditas if k.kategori == nama_kategori]
    else:
        print("Pilihan kategori tidak valid.")
        return

    print("\nDaftar komoditas:")
    for nomor, k in enumerate(komoditas_pilihan, start=1):
        print(f"{nomor}. {k.nama}")
    pilihan_komoditas = input("Pilih nomor komoditas (0 untuk semua): ").strip()
    if pilihan_komoditas in ("", "0"):
        id_komoditas = None
    elif pilihan_komoditas.isdigit() and 1 <= int(pilihan_komoditas) <= len(komoditas_pilihan):
        id_komoditas = komoditas_pilihan[int(pilihan_komoditas) - 1].id
    else:
        print("Pilihan komoditas tidak valid.")
        return

    print("\nDaftar wilayah:")
    for nomor, w in enumerate(wilayah, start=1):
        print(f"{nomor}. {w.nama}")
    pilihan_wilayah = input("Pilih nomor wilayah (0 untuk semua): ").strip()
    if pilihan_wilayah in ("", "0"):
        id_wilayah = None
    elif pilihan_wilayah.isdigit() and 1 <= int(pilihan_wilayah) <= len(wilayah):
        id_wilayah = wilayah[int(pilihan_wilayah) - 1].id
    else:
        print("Pilihan wilayah tidak valid.")
        return

    print("\nTahun tersedia:", ", ".join(map(str, tahun)))
    tahun_teks = input("Pilih tahun (0 untuk semua): ").strip()
    if tahun_teks in ("", "0"):
        tahun_pilihan = None
    elif not tahun_teks.isdigit() or int(tahun_teks) not in tahun:
        print("Tahun tidak tersedia.")
        return
    else:
        tahun_pilihan = int(tahun_teks)

    hasil = produksi_service.cari(
        komoditas_id=id_komoditas,
        wilayah_id=id_wilayah,
        tahun=tahun_pilihan
    )
    tampilkan_daftar_produksi(hasil)
    print(f"\nDitemukan {len(hasil)} data sesuai filter.")


def menu_perbandingan():
    judul("PERBANDINGAN PRODUKSI")
    daftar_komoditas = produksi_service.semua_komoditas()
    daftar_wilayah = produksi_service.semua_wilayah()
    daftar_tahun = produksi_service.semua_tahun()

    print("\nDaftar komoditas:")
    for nomor, k in enumerate(daftar_komoditas, start=1):
        print(f"{nomor}. {k.nama} ({k.kategori})")
    print("0. Kembali")
    nomor = input_pilihan("Pilih nomor komoditas: ", len(daftar_komoditas))
    komoditas_id = daftar_komoditas[nomor - 1].id

    print("\nDaftar wilayah:")
    for nomor, w in enumerate(daftar_wilayah, start=1):
        print(f"{nomor}. {w.nama}")
    teks_wilayah = input("Masukkan nomor wilayah dipisahkan koma: ")
    try:
        nomor_wilayah = [int(x.strip()) for x in teks_wilayah.split(",") if x.strip()]
        if not nomor_wilayah or any(x < 1 or x > len(daftar_wilayah) for x in nomor_wilayah):
            raise ValueError
        id_wilayah = [daftar_wilayah[x - 1].id for x in nomor_wilayah]
    except ValueError:
        print("Nomor wilayah tidak valid.")
        return

    print("\nTahun tersedia:", ", ".join(map(str, daftar_tahun)))
    teks_tahun = input("Masukkan tahun dipisahkan koma: ")
    try:
        tahun = [int(x.strip()) for x in teks_tahun.split(",") if x.strip()]
        if not tahun or any(x not in daftar_tahun for x in tahun):
            raise ValueError
    except ValueError:
        print("Tahun tidak valid.")
        return

    hasil = produksi_service.bandingkan(komoditas_id, id_wilayah, tahun)
    if not hasil or not hasil.ada_data():
        print("Data perbandingan tidak ditemukan.")
        return

    print(f"\n{hasil.komoditas.nama} ({hasil.komoditas.satuan()})")
    print("Wilayah".ljust(22), *(str(t).rjust(14) for t in hasil.tahun))
    garis()
    for baris in hasil.baris:
        nilai = []
        for t in hasil.tahun:
            data = baris.nilai(t)
            nilai.append(format_angka(data.jumlah) if data else "-")
        print(baris.wilayah.nama.ljust(22), *(x.rjust(14) for x in nilai))


def menu_simpan_data(user):
    judul("SIMPAN DATA PRODUKSI")
    kata = input("Cari komoditas atau wilayah yang ingin disimpan: ").strip()
    tahun_teks = input("Tahun produksi (kosongkan jika semua): ").strip()
    if tahun_teks and not tahun_teks.isdigit():
        print("Tahun harus berupa angka.")
        return

    daftar = produksi_service.cari(kata=kata, tahun=int(tahun_teks) if tahun_teks else None)
    produksi = pilih_data_produksi(daftar, "Pilih nomor data yang ingin disimpan: ")
    if produksi is None:
        return

    koleksi = input("Nama koleksi (kosong = Favorit): ").strip()
    catatan = input("Catatan pribadi (boleh dikosongkan): ").strip()
    try:
        simpanan_service.tambah(user.id, produksi.id, koleksi, catatan)
        print("Data berhasil ditambahkan ke Simpanan Pribadi.")
    except pymysql.MySQLError as error:
        print("Data tidak dapat disimpan:", error)


def menu_kelola_simpanan(user):
    judul("SIMPANAN PRIBADI")
    daftar = simpanan_service.milik(user.id)
    if not daftar:
        print("Belum ada data yang disimpan.")
        return

    for nomor, s in enumerate(daftar, start=1):
        p = s.produksi
        print(f"{nomor}. {p.komoditas.nama} | {p.wilayah.nama} | {p.tahun}")
        print(f"   Koleksi: {s.koleksi} | Catatan: {s.catatan or '-'}")

    print("\n0. Kembali")
    pilihan = input("Pilih nomor simpanan untuk dikelola: ").strip()
    if pilihan == "0":
        return
    if not pilihan.isdigit() or not 1 <= int(pilihan) <= len(daftar):
        print("Nomor simpanan tidak valid.")
        return

    simpanan = daftar[int(pilihan) - 1]
    print("\n1. Ubah nama koleksi atau catatan")
    print("2. Hapus dari simpanan")
    print("0. Kembali")
    aksi = input("Pilih tindakan: ").strip()

    if aksi == "1":
        koleksi = input("Nama koleksi baru: ").strip()
        catatan = input("Catatan baru: ").strip()
        simpanan.ubah(koleksi, catatan)
        try:
            simpanan_service.perbarui(simpanan, user.id)
            print("Simpanan berhasil diperbarui.")
        except ValueError as error:
            print("Perubahan gagal:", error)

    elif aksi == "2":
        konfirmasi = input("Hapus data ini dari simpanan? (y/n): ").strip().lower()
        if konfirmasi == "y":
            simpanan_service.hapus(simpanan, user.id)
            print("Data berhasil dihapus dari Simpanan Pribadi.")
        else:
            print("Penghapusan dibatalkan.")


def menu_utama(user):
    while True:
        judul("MINOTABE - MENU PENGGUNA")
        print(f"Pengguna: {user.nama}\n")
        print("1. Dashboard")
        print("2. Informasi Produksi Pangan")
        print("3. Detail Produksi")
        print("4. Search (Pencarian)")
        print("5. Filter Data")
        print("6. Perbandingan Produksi")
        print("7. Simpan Data")
        print("8. Kelola Simpanan")
        print("9. Logout")

        pilihan = input("\nPilih menu: ").strip()
        try:
            if pilihan == "1":
                menu_dashboard()
            elif pilihan == "2":
                menu_informasi_produksi()
            elif pilihan == "3":
                menu_detail_produksi()
            elif pilihan == "4":
                menu_pencarian()
            elif pilihan == "5":
                menu_filter()
            elif pilihan == "6":
                menu_perbandingan()
            elif pilihan == "7":
                menu_simpan_data(user)
            elif pilihan == "8":
                menu_kelola_simpanan(user)
            elif pilihan == "9":
                print(f"\nAnda telah logout. Sampai jumpa, {user.nama}!")
                return
            else:
                print("Pilihan tidak tersedia. Pilih nomor 1 sampai 9.")
        except (ValueError, TypeError) as error:
            print("Permintaan tidak dapat diproses:", error)
        except pymysql.MySQLError as error:
            print("Terjadi masalah pada database:", error)

        input("\nTekan Enter untuk kembali ke menu pengguna...")


def main():
    try:
        while True:
            user = login_register()
            if user is None:
                print("\nAplikasi MINOTABE ditutup.")
                break
            menu_utama(user)
    except pymysql.MySQLError as error:
        print("\nTidak dapat terhubung ke database MySQL.")
        print("Pastikan Laragon aktif dan database minotabe sudah diimpor.")
        print("Detail:", error)


if __name__ == "__main__":
    main()
