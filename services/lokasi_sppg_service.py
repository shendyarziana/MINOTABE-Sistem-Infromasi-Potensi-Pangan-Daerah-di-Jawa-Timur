import math

from models import LokasiSppg


class LokasiSppgService:
    SELECT = """
        SELECT l.id, l.user_id, l.nama_sppg, l.rt, l.rw,
               l.desa_kelurahan, l.wilayah_id,
               w.nama AS wilayah_nama, w.tipe AS wilayah_tipe,
               l.provinsi, l.latitude, l.longitude,
               l.sumber_koordinat, l.akurasi_meter
        FROM lokasi_sppg l
        JOIN wilayah w ON w.id = l.wilayah_id
    """

    def __init__(self, db):
        self.db = db

    def milik(self, user_id):
        row = self.db.ambil_satu(
            self.SELECT + " WHERE l.user_id = %s",
            (user_id,),
        )
        return LokasiSppg.dari_baris(row) if row else None

    def hapus(self, user_id):
        if not isinstance(user_id, int) or user_id < 1:
            raise ValueError("Akun pengguna tidak valid.")

        self.db.jalankan(
            "DELETE FROM lokasi_sppg WHERE user_id = %s",
            (user_id,),
        )
        return self.milik(user_id) is None

    def simpan(
        self,
        user_id,
        nama_sppg,
        rt,
        rw,
        desa_kelurahan,
        wilayah_id,
        provinsi,
        latitude,
        longitude,
        sumber_koordinat,
        akurasi_meter=None,
    ):
        if not isinstance(user_id, int) or user_id < 1:
            raise ValueError("Akun pengguna tidak valid.")
        if not isinstance(wilayah_id, int) or wilayah_id < 1:
            raise ValueError("Pilih kabupaten atau kota.")

        nama_sppg = self._optional_text(nama_sppg, "Nama SPPG", 150)
        rt = self._optional_text(rt, "RT", 10)
        rw = self._optional_text(rw, "RW", 10)
        desa_kelurahan = self._required_text(
            desa_kelurahan, "Desa/kelurahan", 120
        )
        provinsi = self._required_text(provinsi, "Provinsi", 100)

        latitude = self._coordinate(latitude, "Latitude", -90, 90)
        longitude = self._coordinate(longitude, "Longitude", -180, 180)

        if sumber_koordinat not in ("peta_manual", "gps"):
            raise ValueError("Sumber koordinat tidak valid.")
        if akurasi_meter is not None:
            akurasi_meter = self._coordinate(
                akurasi_meter, "Akurasi GPS", 0, float("inf")
            )

        self.db.jalankan(
            """
            INSERT INTO lokasi_sppg (
                user_id, nama_sppg, rt, rw, desa_kelurahan, wilayah_id,
                provinsi, latitude, longitude, sumber_koordinat, akurasi_meter
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                nama_sppg = VALUES(nama_sppg),
                rt = VALUES(rt),
                rw = VALUES(rw),
                desa_kelurahan = VALUES(desa_kelurahan),
                wilayah_id = VALUES(wilayah_id),
                provinsi = VALUES(provinsi),
                latitude = VALUES(latitude),
                longitude = VALUES(longitude),
                sumber_koordinat = VALUES(sumber_koordinat),
                akurasi_meter = VALUES(akurasi_meter)
            """,
            (
                user_id,
                nama_sppg,
                rt,
                rw,
                desa_kelurahan,
                wilayah_id,
                provinsi,
                latitude,
                longitude,
                sumber_koordinat,
                akurasi_meter,
            ),
        )
        return self.milik(user_id)

    @staticmethod
    def _required_text(value, label, maximum_length):
        value = str(value or "").strip()
        if not value:
            raise ValueError(f"{label} wajib diisi.")
        if len(value) > maximum_length:
            raise ValueError(f"{label} maksimal {maximum_length} karakter.")
        return value

    @classmethod
    def _optional_text(cls, value, label, maximum_length):
        value = str(value or "").strip()
        if not value:
            return None
        if len(value) > maximum_length:
            raise ValueError(f"{label} maksimal {maximum_length} karakter.")
        return value

    @staticmethod
    def _coordinate(value, label, minimum, maximum):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{label} harus berupa angka.") from None
        if not math.isfinite(value) or not minimum <= value <= maximum:
            raise ValueError(f"{label} berada di luar rentang yang valid.")
        return value
