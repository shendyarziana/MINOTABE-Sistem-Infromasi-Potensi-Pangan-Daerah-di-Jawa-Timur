from models import Produksi, Komoditas, Wilayah, Perbandingan, Dashboard


class ProduksiService:
    SELECT = """
        SELECT p.id, p.tahun, p.jumlah, p.status,
               k.id AS komoditas_id, k.nama AS komoditas, k.kategori,
               w.id AS wilayah_id, w.nama AS wilayah, w.tipe AS tipe_wilayah
        FROM produksi p
        JOIN komoditas k ON k.id = p.komoditas_id
        JOIN wilayah w ON w.id = p.wilayah_id
    """

    def __init__(self, db):
        self.db = db

    def cari(self, kata="", komoditas_id=None, wilayah_id=None, tahun=None, kategori=None):
        sql = self.SELECT + " WHERE 1 = 1"
        param = []
        if kata:
            sql += " AND (k.nama LIKE %s OR w.nama LIKE %s)"
            param += ["%" + kata + "%", "%" + kata + "%"]
        if kategori:
            sql += " AND k.kategori = %s"
            param.append(kategori)
        if komoditas_id:
            sql += " AND p.komoditas_id = %s"
            param.append(komoditas_id)
        if wilayah_id:
            sql += " AND p.wilayah_id = %s"
            param.append(wilayah_id)
        if tahun:
            sql += " AND p.tahun = %s"
            param.append(tahun)
        sql += " ORDER BY p.tahun DESC, k.nama, w.nama"
        return [Produksi.dari_baris(b) for b in self.db.ambil_semua(sql, param)]

    def ambil(self, id):
        baris = self.db.ambil_satu(self.SELECT + " WHERE p.id = %s", (id,))
        return Produksi.dari_baris(baris) if baris else None

    def riwayat(self, produksi):
        """Data komoditas dan wilayah yang sama pada tahun-tahun lain."""
        sql = self.SELECT + " WHERE p.komoditas_id = %s AND p.wilayah_id = %s ORDER BY p.tahun"
        baris = self.db.ambil_semua(sql, (produksi.komoditas.id, produksi.wilayah.id))
        return [Produksi.dari_baris(b) for b in baris]

    def bandingkan(self, komoditas_id, daftar_wilayah_id, daftar_tahun):
        komoditas = next((k for k in self.semua_komoditas() if k.id == komoditas_id), None)
        if komoditas is None:
            return None
        w = ",".join(["%s"] * len(daftar_wilayah_id))
        t = ",".join(["%s"] * len(daftar_tahun))
        sql = self.SELECT + f" WHERE p.komoditas_id = %s AND p.wilayah_id IN ({w}) AND p.tahun IN ({t})"
        baris = self.db.ambil_semua(sql, [komoditas_id] + daftar_wilayah_id + daftar_tahun)
        wilayah = [w for w in self.semua_wilayah() if w.id in daftar_wilayah_id]
        return Perbandingan(komoditas, wilayah, daftar_tahun, [Produksi.dari_baris(b) for b in baris])

    def dashboard(self, tahun):
        return Dashboard(tahun, self.cari(tahun=tahun))

    # data untuk pilihan filter
    def semua_komoditas(self):
        baris = self.db.ambil_semua("SELECT id, nama, kategori FROM komoditas ORDER BY nama")
        return [Komoditas.buat(b["kategori"], b["id"], b["nama"]) for b in baris]

    def semua_wilayah(self):
        baris = self.db.ambil_semua("SELECT id, nama, tipe FROM wilayah ORDER BY id")
        return [Wilayah(b["id"], b["nama"], b["tipe"]) for b in baris]

    def koordinat_wilayah(self, daftar_wilayah_id):
        identifiers = list(dict.fromkeys(daftar_wilayah_id))
        if not identifiers:
            return {}
        placeholders = ",".join(["%s"] * len(identifiers))
        baris = self.db.ambil_semua(
            "SELECT id, latitude, longitude FROM wilayah "
            f"WHERE id IN ({placeholders})",
            identifiers,
        )
        return {
            row["id"]: (row["latitude"], row["longitude"])
            for row in baris
        }

    def semua_tahun(self):
        baris = self.db.ambil_semua("SELECT DISTINCT tahun FROM produksi ORDER BY tahun DESC")
        return [b["tahun"] for b in baris]
