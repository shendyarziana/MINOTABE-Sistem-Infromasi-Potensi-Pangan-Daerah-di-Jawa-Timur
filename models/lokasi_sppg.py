from dataclasses import dataclass


@dataclass(frozen=True)
class LokasiSppg:
    id: int
    user_id: int
    nama_sppg: str | None
    rt: str | None
    rw: str | None
    desa_kelurahan: str
    wilayah_id: int
    wilayah_nama: str
    wilayah_tipe: str
    provinsi: str
    latitude: float
    longitude: float
    sumber_koordinat: str
    akurasi_meter: float | None

    @classmethod
    def dari_baris(cls, baris):
        return cls(
            id=baris["id"],
            user_id=baris["user_id"],
            nama_sppg=baris["nama_sppg"],
            rt=baris["rt"],
            rw=baris["rw"],
            desa_kelurahan=baris["desa_kelurahan"],
            wilayah_id=baris["wilayah_id"],
            wilayah_nama=baris["wilayah_nama"],
            wilayah_tipe=baris["wilayah_tipe"],
            provinsi=baris["provinsi"],
            latitude=float(baris["latitude"]),
            longitude=float(baris["longitude"]),
            sumber_koordinat=baris["sumber_koordinat"],
            akurasi_meter=(
                float(baris["akurasi_meter"])
                if baris["akurasi_meter"] is not None
                else None
            ),
        )
