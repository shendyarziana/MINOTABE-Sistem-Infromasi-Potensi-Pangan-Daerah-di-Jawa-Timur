from abc import ABC, abstractmethod


# ABSTRACTION: Komoditas adalah abstract class. Ia hanya menetapkan apa yang
# wajib dimiliki setiap komoditas, tanpa menentukan caranya.
class Komoditas(ABC):
    def __init__(self, id, nama):
        self.__id = id        # private
        self.__nama = nama    # private

    @property
    def id(self):
        return self.__id

    @property
    def nama(self):
        return self.__nama

    @abstractmethod
    def satuan(self):
        pass

    @abstractmethod
    def ke_ton(self, jumlah):
        pass

    @abstractmethod
    def jenis(self):
        pass

    # method konkret: sama untuk semua komoditas
    def __str__(self):
        return self.nama

    @classmethod
    def buat(cls, kategori, id, nama):
        """Alternative constructor: membuat objek sesuai kategorinya."""
        kelas = {"Tanaman Pangan": TanamanPangan,
                 "Peternakan": Peternakan,
                 "Hortikultura": Hortikultura}[kategori]
        return kelas(id, nama)


# INHERITANCE + POLYMORPHISM: tiga class turunan mengisi method abstract
# dengan cara berbeda. Pemanggilnya cukup menulis komoditas.ke_ton(jumlah).
class TanamanPangan(Komoditas):
    def __init__(self, id, nama):
        super().__init__(id, nama)
        self.kategori = "Tanaman Pangan"

    def satuan(self):
        return "ton"

    def ke_ton(self, jumlah):
        return jumlah

    def jenis(self):
        return "Hasil panen tanaman pangan"


class Peternakan(Komoditas):
    def __init__(self, id, nama):
        super().__init__(id, nama)
        self.kategori = "Peternakan"

    def satuan(self):
        return "kg"

    def ke_ton(self, jumlah):
        return jumlah / 1000

    def jenis(self):
        return "Hasil peternakan"


class Hortikultura(Komoditas):
    def __init__(self, id, nama):
        super().__init__(id, nama)
        self.kategori = "Hortikultura"

    def satuan(self):
        return "kuintal"

    def ke_ton(self, jumlah):
        return jumlah / 10

    def jenis(self):
        return "Hasil buah dan sayur"
