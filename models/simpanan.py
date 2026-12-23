
from dataclasses import dataclass
from .produksi import Produksi


@dataclass
class Simpanan:
    """Data produksi yang disimpan pengguna ke dalam sebuah koleksi."""
    id: int
    user_id: int
    produksi: Produksi
    koleksi: str = "Favorit"
    catatan: str = ""

    def ubah(self, koleksi, catatan):
        self.koleksi = koleksi.strip() or "Favorit"
        self.catatan = catatan.strip()

    def hapus(self, database):
        """Menghapus simpanan milik pengguna dari database."""
        query = """
            DELETE FROM simpanan
            WHERE simpanan_id = %s AND user_id = %s
        """
        return database.execute(query, (self.id, self.user_id))

    @classmethod
    def dari_baris(cls, baris):
        return cls(baris["simpanan_id"], baris["user_id"], Produksi.dari_baris(baris),
                   baris["nama_koleksi"], baris["catatan"] or "")
