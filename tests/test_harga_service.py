import unittest

from services.harga_service import HargaService


class FakeDatabase:
    def __init__(self):
        self.all_results = []
        self.single_results = []
        self.calls = []

    def ambil_semua(self, query, params=()):
        self.calls.append(("all", query, params))
        return self.all_results.pop(0)

    def ambil_satu(self, query, params=()):
        self.calls.append(("one", query, params))
        return self.single_results.pop(0)


class HargaServiceTests(unittest.TestCase):
    def test_lists_available_semesters_with_pymysql_parameter(self):
        database = FakeDatabase()
        database.all_results = [[
            {
                "tahun": 2025,
                "semester": 2,
                "awal": "2025-07-01",
                "akhir": "2025-12-01",
            }
        ]]
        service = HargaService(database)

        periods = service.periode_tersedia(10)

        self.assertEqual(periods[0]["semester"], 2)
        _, query, params = database.calls[0]
        self.assertIn("WHERE komoditas_id = %s", query)
        self.assertEqual(params, (10,))

    def test_loads_trend_and_summary_using_bound_dates(self):
        database = FakeDatabase()
        database.all_results = [
            [{"periode": "2025-07-01", "harga": 14000}],
            [{"nama": "Bayam", "bulan_lalu": 100, "bulan_ini": 120}],
        ]
        database.single_results = [
            {"rata_rata": 13000, "jumlah_bulan": 6},
            {"nama": "Cabai Rawit"},
            None,
            {"jumlah_komoditas": 7, "naik": 5, "turun": 2},
        ]
        service = HargaService(database)

        result = service.tren(10, "2025-07-01", "2025-12-01")

        self.assertEqual(result["rata_rata"]["jumlah_bulan"], 6)
        self.assertEqual(result["ringkasan"][0]["nama"], "Bayam")
        self.assertIsNone(result["penurunan"])
        self.assertEqual(len(database.calls), 6)
        # Calls are grouped by method in the service: series, average, summary,
        # increase, decrease, and aggregate.
        self.assertEqual(
            [call[2] for call in database.calls],
            [
                (10, "2025-07-01", "2025-12-01"),
                (10, "2025-07-01", "2025-12-01"),
                ("2025-12-01",) * 4,
                ("2025-12-01",) * 2,
                ("2025-12-01",) * 2,
                ("2025-12-01",) * 2,
            ],
        )
        self.assertTrue(all("?" not in call[1] for call in database.calls))
        summary_query = database.calls[2][1]
        self.assertIn("JOIN harga_produsen n", summary_query)
        self.assertIn("JOIN harga_produsen s", summary_query)
        self.assertNotIn("k.utama = 1", summary_query)


if __name__ == "__main__":
    unittest.main()
