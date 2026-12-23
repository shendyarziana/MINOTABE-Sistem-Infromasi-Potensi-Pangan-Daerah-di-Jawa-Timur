from .komoditas import Komoditas
from .wilayah import Wilayah


class Produksi:
    """Satu data produksi: komoditas, wilayah, tahun, dan jumlah."""

    def __init__(self, id, komoditas, wilayah, tahun, jumlah, status="tetap"):
        self.id = id
        self.komoditas = komoditas   # association: menyimpan objek Komoditas
        self.wilayah = wilayah       # association: menyimpan objek Wilayah
        self.tahun = tahun
        self.status = status
        self.jumlah = jumlah         # lewat setter, jadi ikut divalidasi

    # ENCAPSULATION: jumlah disimpan private, diubah lewat setter yang divalidasi
    @property
    def jumlah(self):
        return self.__jumlah

    @jumlah.setter
    def jumlah(self, nilai):
        if nilai < 0:
            raise ValueError("Jumlah produksi tidak boleh negatif")
        self.__jumlah = float(nilai)

    def jumlah_ton(self):
        return self.komoditas.ke_ton(self.jumlah)

    def __str__(self):
        return f"{self.komoditas} di {self.wilayah} ({self.tahun})"

    @classmethod
    def dari_baris(cls, baris):
        """Alternative constructor: membuat objek dari satu baris database."""
        komoditas = Komoditas.buat(baris["kategori"], baris["komoditas_id"], baris["komoditas"])
        wilayah = Wilayah(baris["wilayah_id"], baris["wilayah"], baris["tipe_wilayah"])
        return cls(baris["id"], komoditas, wilayah, baris["tahun"], baris["jumlah"], baris["status"])
