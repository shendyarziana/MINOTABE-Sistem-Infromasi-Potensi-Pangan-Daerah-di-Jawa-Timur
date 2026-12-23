import unittest

from services.lokasi_sppg_service import LokasiSppgService


class FakeDatabase:
    def __init__(self, row=None):
        self.row = row
        self.queries = []

    def ambil_satu(self, query, params):
        self.queries.append((query, params))
        if any("DELETE FROM lokasi_sppg" in statement for statement, _ in self.queries):
            return None
        return self.row

    def jalankan(self, query, params):
        self.queries.append((query, params))
        return 1


class LokasiSppgServiceTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "id": 4,
            "user_id": 12,
            "nama_sppg": "SPPG Bojonegoro",
            "rt": "003",
            "rw": "002",
            "desa_kelurahan": "Desa Tarik",
            "wilayah_id": 8,
            "wilayah_nama": "Sidoarjo",
            "wilayah_tipe": "kabupaten",
            "provinsi": "Jawa Timur",
            "latitude": "-7.4567210",
            "longitude": "112.5238140",
            "sumber_koordinat": "peta_manual",
            "akurasi_meter": None,
        }
        self.db = FakeDatabase(self.row)
        self.service = LokasiSppgService(self.db)

    def test_loads_only_location_owned_by_requested_user(self):
        location = self.service.milik(12)

        self.assertEqual(location.user_id, 12)
        query, params = self.db.queries[0]
        self.assertIn("WHERE l.user_id = %s", query)
        self.assertEqual(params, (12,))

    def test_saves_with_upsert_and_preserves_leading_zeroes(self):
        self.service.simpan(
            12,
            "SPPG Bojonegoro",
            "003",
            "002",
            "Desa Tarik",
            8,
            "Jawa Timur",
            "-7.456721",
            "112.523814",
            "peta_manual",
        )

        save_query, params = self.db.queries[0]
        self.assertIn("ON DUPLICATE KEY UPDATE", save_query)
        self.assertEqual(params[2:4], ("003", "002"))
        self.assertEqual(params[0], 12)
        self.assertEqual(self.db.queries[1][1], (12,))

    def test_rejects_out_of_range_coordinates_before_database_write(self):
        with self.assertRaisesRegex(ValueError, "Latitude"):
            self.service.simpan(
                12,
                None,
                "",
                "",
                "Desa Tarik",
                8,
                "Jawa Timur",
                95,
                112.5,
                "peta_manual",
            )

        self.assertEqual(self.db.queries, [])

    def test_deletes_only_the_requested_users_location(self):
        deleted = self.service.hapus(12)

        self.assertTrue(deleted)
        delete_query, delete_params = self.db.queries[0]
        self.assertEqual(delete_query, "DELETE FROM lokasi_sppg WHERE user_id = %s")
        self.assertEqual(delete_params, (12,))
        self.assertIn("WHERE l.user_id = %s", self.db.queries[1][0])
        self.assertEqual(self.db.queries[1][1], (12,))

    def test_rejects_invalid_user_before_delete(self):
        with self.assertRaisesRegex(ValueError, "Akun pengguna"):
            self.service.hapus(0)

        self.assertEqual(self.db.queries, [])


if __name__ == "__main__":
    unittest.main()
