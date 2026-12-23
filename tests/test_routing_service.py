import unittest

from services.routing_service import OsrmRoutingService, RoutingError


class FakeOsrmService(OsrmRoutingService):
    def __init__(self, response):
        self.response = response
        self.requested_url = None

    def _request_json(self, url):
        self.requested_url = url
        return self.response


class OsrmRoutingServiceTests(unittest.TestCase):
    def test_requests_driving_distances_from_one_origin_to_all_targets(self):
        service = FakeOsrmService({
            "code": "Ok",
            "distances": [[12000.0, 34000.0]],
            "durations": [[900.0, 2400.0]],
        })

        distances = service.jarak_ke_banyak(
            (-7.5, 112.2),
            [(-7.6, 112.3), (-7.7, 112.4)],
        )

        self.assertIn("/table/v1/driving/112.2000000,-7.5000000;", service.requested_url)
        self.assertIn("sources=0", service.requested_url)
        self.assertEqual(
            distances,
            [
                {"distance_m": 12000.0, "duration_s": 900.0},
                {"distance_m": 34000.0, "duration_s": 2400.0},
            ],
        )

    def test_keeps_unreachable_destinations_as_missing_distance(self):
        service = FakeOsrmService({
            "code": "Ok",
            "distances": [[None]],
            "durations": [[None]],
        })

        self.assertEqual(
            service.jarak_ke_banyak((-7.5, 112.2), [(-7.6, 112.3)]),
            [{"distance_m": None, "duration_s": None}],
        )

    def test_decodes_osrm_geojson_coordinates_as_latitude_longitude(self):
        service = FakeOsrmService({
            "code": "Ok",
            "routes": [{
                "distance": 1250,
                "duration": 300,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[112.2, -7.5], [112.3, -7.6]],
                },
            }],
        })

        route = service.rute((-7.5, 112.2), (-7.6, 112.3))

        self.assertEqual(route["positions"], [(-7.5, 112.2), (-7.6, 112.3)])
        self.assertEqual(route["distance_m"], 1250)
        self.assertEqual(route["duration_s"], 300)

    def test_rejects_malformed_distance_response(self):
        service = FakeOsrmService({
            "code": "Ok",
            "distances": [[]],
            "durations": [[]],
        })

        with self.assertRaisesRegex(RoutingError, "tidak lengkap"):
            service.jarak_ke_banyak((-7.5, 112.2), [(-7.6, 112.3)])

    def test_rejects_invalid_coordinates(self):
        service = FakeOsrmService({})

        with self.assertRaisesRegex(RoutingError, "rentang"):
            service.rute((91, 112.2), (-7.6, 112.3))


if __name__ == "__main__":
    unittest.main()
