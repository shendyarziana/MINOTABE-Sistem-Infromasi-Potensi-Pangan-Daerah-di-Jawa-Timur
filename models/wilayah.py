from dataclasses import dataclass


@dataclass(frozen=True)
class Wilayah:
    """Data wilayah. frozen=True: setelah dibuat tidak bisa diubah."""
    id: int
    nama: str
    tipe: str  # kabupaten, kota, atau provinsi

    def __str__(self):
        return self.nama
