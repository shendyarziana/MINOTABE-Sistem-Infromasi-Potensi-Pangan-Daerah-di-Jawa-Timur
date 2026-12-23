class HargaService:
    def __init__(self, db):
        self.db = db

    def semua_komoditas(self):
        return self.db.ambil_semua(
            """
            SELECT id, nama, satuan, kategori
            FROM harga_komoditas
            ORDER BY utama DESC, nama
            """
        )

    def periode_tersedia(self, komoditas_id):
        return self.db.ambil_semua(
            """
            SELECT YEAR(periode) AS tahun,
                   IF(MONTH(periode) <= 6, 1, 2) AS semester,
                   MIN(periode) AS awal,
                   MAX(periode) AS akhir
            FROM harga_produsen
            WHERE komoditas_id = %s
            GROUP BY YEAR(periode), IF(MONTH(periode) <= 6, 1, 2)
            ORDER BY tahun DESC, semester DESC
            """,
            (komoditas_id,),
        )

    def tren(self, komoditas_id, awal, akhir):
        return {
            "bulanan": self.db.ambil_semua(
                """
                SELECT periode, harga
                FROM harga_produsen
                WHERE komoditas_id = %s AND periode BETWEEN %s AND %s
                ORDER BY periode
                """,
                (komoditas_id, awal, akhir),
            ),
            "rata_rata": self.db.ambil_satu(
                """
                SELECT ROUND(AVG(harga)) AS rata_rata, COUNT(*) AS jumlah_bulan
                FROM harga_produsen
                WHERE komoditas_id = %s AND periode BETWEEN %s AND %s
                """,
                (komoditas_id, awal, akhir),
            ),
            "ringkasan": self.db.ambil_semua(
                """
                SELECT k.nama, k.satuan,
                       s.harga AS bulan_lalu,
                       n.harga AS bulan_ini,
                       (SELECT ROUND(AVG(h.harga))
                        FROM harga_produsen h
                        WHERE h.komoditas_id = k.id
                          AND h.periode BETWEEN DATE_SUB(%s, INTERVAL 5 MONTH) AND %s
                       ) AS rata_6_bulan,
                       n.harga - s.harga AS selisih,
                       ROUND((n.harga - s.harga) / s.harga * 100, 1) AS persen
                FROM harga_komoditas k
                JOIN harga_produsen n
                  ON n.komoditas_id = k.id AND n.periode = %s
                JOIN harga_produsen s
                  ON s.komoditas_id = k.id
                 AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
                ORDER BY persen DESC
                """,
                (akhir, akhir, akhir, akhir),
            ),
            "kenaikan": self.db.ambil_satu(
                """
                SELECT k.nama, k.satuan, n.harga,
                       n.harga - s.harga AS selisih,
                       ROUND((n.harga - s.harga) / s.harga * 100, 1) AS persen
                FROM harga_komoditas k
                JOIN harga_produsen n
                  ON n.komoditas_id = k.id AND n.periode = %s
                JOIN harga_produsen s
                  ON s.komoditas_id = k.id
                 AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
                WHERE k.utama = 1 AND n.harga > s.harga
                ORDER BY persen DESC
                LIMIT 1
                """,
                (akhir, akhir),
            ),
            "penurunan": self.db.ambil_satu(
                """
                SELECT k.nama, k.satuan, n.harga,
                       n.harga - s.harga AS selisih,
                       ROUND((n.harga - s.harga) / s.harga * 100, 1) AS persen
                FROM harga_komoditas k
                JOIN harga_produsen n
                  ON n.komoditas_id = k.id AND n.periode = %s
                JOIN harga_produsen s
                  ON s.komoditas_id = k.id
                 AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
                WHERE k.utama = 1 AND n.harga < s.harga
                ORDER BY persen ASC
                LIMIT 1
                """,
                (akhir, akhir),
            ),
            "perubahan": self.db.ambil_satu(
                """
                SELECT COUNT(*) AS jumlah_komoditas,
                       ROUND(AVG((n.harga - s.harga) / s.harga * 100), 1)
                           AS rata_persen,
                       SUM(n.harga > s.harga) AS naik,
                       SUM(n.harga < s.harga) AS turun
                FROM harga_komoditas k
                JOIN harga_produsen n
                  ON n.komoditas_id = k.id AND n.periode = %s
                JOIN harga_produsen s
                  ON s.komoditas_id = k.id
                 AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
                WHERE k.utama = 1
                """,
                (akhir, akhir),
            ),
        }
