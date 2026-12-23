class BarisPerbandingan:
    """Satu baris hasil banding: satu wilayah dengan data tiap tahun."""

    def __init__(self, wilayah, data_per_tahun):
        self.wilayah = wilayah
        self.__data = data_per_tahun   # {tahun: Produksi}

    def nilai(self, tahun):
        return self.__data.get(tahun)


class Perbandingan:
    """Hasil perbandingan satu komoditas pada beberapa wilayah dan tahun."""

    def __init__(self, komoditas, daftar_wilayah, daftar_tahun, daftar_produksi):
        self.komoditas = komoditas
        self.tahun = sorted(daftar_tahun)
        # composition: baris dibuat dan dikelola sendiri oleh Perbandingan
        self.baris = []
        for wilayah in daftar_wilayah:
            data = {p.tahun: p for p in daftar_produksi if p.wilayah.id == wilayah.id}
            self.baris.append(BarisPerbandingan(wilayah, data))

    def ada_data(self):
        return any(b.nilai(t) for b in self.baris for t in self.tahun)

    def __len__(self):
        return len(self.baris)
