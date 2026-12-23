class Dashboard:
    """Ringkasan produksi untuk satu tahun."""

    def __init__(self, tahun, daftar_produksi):
        self.tahun = tahun
        # aggregation: Dashboard menampung produksi yang dibuat dari luar
        self.daftar = list(daftar_produksi)
        # Beras tidak dihitung pada total karena berasal dari padi
        self.__untuk_total = [p for p in self.daftar if p.komoditas.nama != "Beras"]

    def jumlah_komoditas(self):
        return len({p.komoditas.id for p in self.daftar})

    def jumlah_wilayah(self):
        return len({p.wilayah.id for p in self.daftar if p.wilayah.tipe != "provinsi"})

    def total_produksi(self):
        return sum(p.jumlah_ton() for p in self.__untuk_total)

    def per_kategori(self):
        hasil = {}
        for p in self.__untuk_total:
            hasil[p.komoditas.kategori] = hasil.get(p.komoditas.kategori, 0) + p.jumlah_ton()
        return sorted(hasil.items(), key=lambda x: x[1], reverse=True)

    def wilayah_terbesar(self, banyak=5):
        hasil = {}
        for p in self.__untuk_total:
            if p.wilayah.tipe != "provinsi":
                hasil[p.wilayah.nama] = hasil.get(p.wilayah.nama, 0) + p.jumlah_ton()
        return sorted(hasil.items(), key=lambda x: x[1], reverse=True)[:banyak]
