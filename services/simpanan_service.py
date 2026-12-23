from pymysql.err import IntegrityError
from models import Simpanan


class SimpananService:
    SELECT = """
        SELECT s.id AS simpanan_id, s.user_id, s.nama_koleksi, s.catatan,
               p.id, p.tahun, p.jumlah, p.status,
               k.id AS komoditas_id, k.nama AS komoditas, k.kategori,
               w.id AS wilayah_id, w.nama AS wilayah, w.tipe AS tipe_wilayah
        FROM simpanan s
        JOIN produksi p ON p.id = s.produksi_id
        JOIN komoditas k ON k.id = p.komoditas_id
        JOIN wilayah w ON w.id = p.wilayah_id
    """

    def __init__(self, db):
        self.db = db

    def tambah(self, user_id, produksi_id, koleksi, catatan):
        self.db.jalankan(
            "INSERT INTO simpanan (user_id, produksi_id, nama_koleksi, catatan) VALUES (%s, %s, %s, %s) "
            "ON DUPLICATE KEY UPDATE nama_koleksi = VALUES(nama_koleksi), "
            "catatan = VALUES(catatan)",
            (user_id, produksi_id, koleksi.strip() or "Favorit", catatan.strip() or None))

    def milik(self, user_id):
        sql = self.SELECT + " WHERE s.user_id = %s ORDER BY s.nama_koleksi, s.id DESC"
        return [Simpanan.dari_baris(b) for b in self.db.ambil_semua(sql, (user_id,))]

    def ambil(self, id, user_id):
        baris = self.db.ambil_satu(self.SELECT + " WHERE s.id = %s AND s.user_id = %s", (id, user_id))
        return Simpanan.dari_baris(baris) if baris else None

    def perbarui(self, simpanan, user_id):
        try:
            self.db.jalankan(
                "UPDATE simpanan SET nama_koleksi = %s, catatan = %s "
                "WHERE id = %s AND user_id = %s",
                (simpanan.koleksi, simpanan.catatan or None, simpanan.id, user_id)
            )
        except IntegrityError:
            raise ValueError("Data itu sudah ada di koleksi tersebut.")

    def hapus(self, simpanan, user_id):
        self.db.jalankan(
            "DELETE FROM simpanan WHERE id = %s AND user_id = %s",
            (simpanan.id, user_id)
        )
