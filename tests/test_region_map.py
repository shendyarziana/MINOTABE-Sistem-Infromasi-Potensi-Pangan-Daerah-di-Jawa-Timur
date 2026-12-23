import json
import os
import tempfile
import unittest

from utils.region_map import (
    DECLINE_COLOR,
    GROWTH_COLOR,
    MILD_DECLINE_COLOR,
    NEUTRAL_COLOR,
    NO_DATA_COLOR,
    get_region_rings,
    load_region_boundaries,
    normalize_boundary_name,
    production_change_percent,
    region_label_position,
    trend_color,
)


class RegionMapTests(unittest.TestCase):
    def test_normalizes_administrative_prefix_without_merging_cities(self):
        self.assertEqual(normalize_boundary_name("Kabupaten Pacitan"), "pacitan")
        self.assertEqual(normalize_boundary_name("Kota Kediri"), "kotakediri")

    def test_city_matching_prefers_city_over_same_named_regency(self):
        regency_ring = [(0, 0), (0, 1), (1, 1), (0, 0)]
        city_ring = [(2, 2), (2, 3), (3, 3), (2, 2)]
        boundaries = {"kediri": [regency_ring], "kotakediri": [city_ring]}

        self.assertEqual(get_region_rings(boundaries, "Kediri", "kabupaten"), [regency_ring])
        self.assertEqual(get_region_rings(boundaries, "Kota Kediri", "kota"), [city_ring])
        self.assertEqual(get_region_rings(boundaries, "Kediri", "kota"), [city_ring])

    def test_loads_polygon_and_multipolygon_outer_rings(self):
        polygon = {
            "type": "Polygon",
            "coordinates": [
                [[100, 0], [101, 0], [101, 1], [100, 0]],
                [[100.2, 0.2], [100.3, 0.2], [100.2, 0.2]],
            ],
        }
        multipolygon = {
            "type": "MultiPolygon",
            "coordinates": [
                [[[110, 0], [111, 0], [111, 1], [110, 0]]],
                [[[120, 0], [121, 0], [121, 1], [120, 0]]],
            ],
        }
        data = {
            "features": [
                {
                    "properties": {"shapeName": "Kabupaten Pacitan"},
                    "geometry": polygon,
                },
                {
                    "properties": {"shapeName": "Kota Surabaya"},
                    "geometry": multipolygon,
                },
            ]
        }

        with tempfile.TemporaryDirectory() as directory:
            source_path = os.path.join(directory, "boundaries.json")
            with open(source_path, "w", encoding="utf-8") as source:
                json.dump(data, source)
            boundaries = load_region_boundaries(source_path)

        self.assertEqual(boundaries["pacitan"], [[(0, 100), (0, 101), (1, 101), (0, 100)]])
        self.assertEqual(len(get_region_rings(boundaries, "Surabaya", "kota")), 2)

    def test_region_label_position_uses_interior_point_for_concave_polygon(self):
        concave_ring = [
            (0, 0),
            (0, 4),
            (1, 4),
            (1, 1),
            (4, 1),
            (4, 0),
            (0, 0),
        ]

        position = region_label_position([concave_ring])

        self.assertIsNotNone(position)
        self.assertLess(position[0], 1)
        self.assertGreater(position[1], 0)
        self.assertLess(position[1], 4)

    def test_region_label_position_uses_largest_multipolygon_part(self):
        small_part = [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)]
        large_part = [(10, 10), (10, 14), (14, 14), (14, 10), (10, 10)]

        position = region_label_position([small_part, large_part])

        self.assertEqual(position, (12, 12))

    def test_percentage_change_handles_missing_and_zero_baselines(self):
        self.assertEqual(production_change_percent(100, 85), -15)
        self.assertEqual(production_change_percent(100, 115), 15)
        self.assertIsNone(production_change_percent(0, 20))
        self.assertIsNone(production_change_percent(None, 20))

    def test_color_scale_is_neutral_at_zero_and_clamped_at_fifteen_percent(self):
        self.assertEqual(trend_color(-15), DECLINE_COLOR)
        self.assertEqual(trend_color(-7.5), MILD_DECLINE_COLOR)
        self.assertEqual(trend_color(0), NEUTRAL_COLOR)
        self.assertEqual(trend_color(15), GROWTH_COLOR)
        self.assertEqual(trend_color(-30), DECLINE_COLOR)
        self.assertEqual(trend_color(30), GROWTH_COLOR)
        self.assertEqual(trend_color(None), NO_DATA_COLOR)


if __name__ == "__main__":
    unittest.main()
