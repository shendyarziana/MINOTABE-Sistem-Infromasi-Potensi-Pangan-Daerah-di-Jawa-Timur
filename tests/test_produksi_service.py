import unittest

from services.produksi_service import ProduksiService


class FakeDatabase:
    def __init__(self):
        self.queries = []

    def ambil_semua(self, query, params=None):
        self.queries.append((query, params))
        return [
            {"id": 1, "latitude": "-8.12", "longitude": "111.17"},
            {"id": 2, "latitude": None, "longitude": None},
        ]


class ProduksiServiceTests(unittest.TestCase):
    def test_loads_coordinates_only_for_requested_regions(self):
        database = FakeDatabase()
        service = ProduksiService(database)

        coordinates = service.koordinat_wilayah([1, 2, 1])

        self.assertEqual(
            coordinates,
            {1: ("-8.12", "111.17"), 2: (None, None)},
        )
        query, params = database.queries[0]
        self.assertIn("SELECT id, latitude, longitude FROM wilayah", query)
        self.assertEqual(params, [1, 2])

    def test_skips_database_call_for_no_regions(self):
        database = FakeDatabase()
        service = ProduksiService(database)

        self.assertEqual(service.koordinat_wilayah([]), {})
        self.assertEqual(database.queries, [])


if __name__ == "__main__":
    unittest.main()
