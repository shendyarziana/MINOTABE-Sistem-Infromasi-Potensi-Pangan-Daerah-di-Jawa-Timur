import unittest
from types import SimpleNamespace

from ui.screens.comparison import (
    ComparisonPage,
    _production_trend_segments,
    _rank_route_distances,
)
from ui.theme import COLORS


class ProductionTrendChartTests(unittest.TestCase):
    def test_comparison_renders_table_then_charts_then_map(self):
        rendered = []
        page = SimpleNamespace(
            _clear_results=lambda: None,
            result_heading=SimpleNamespace(configure=lambda **kwargs: None),
            _render_table=lambda result, years: rendered.append("table"),
            _render_charts=lambda result, years: rendered.append("charts"),
            _render_map=lambda result, years: rendered.append("map"),
        )
        result = SimpleNamespace(
            komoditas=SimpleNamespace(nama="Padi"),
            tahun=[2023, 2024],
        )

        ComparisonPage._render_result(page, result)

        self.assertEqual(rendered, ["table", "charts", "map"])

    def test_route_ranking_sorts_by_road_distance_and_puts_unreachable_last(self):
        ranked = _rank_route_distances(
            [
                {"id": 1, "name": "Banyuwangi"},
                {"id": 2, "name": "Blitar"},
                {"id": 3, "name": "Jember"},
            ],
            [
                {"distance_m": 82000, "duration_s": 6000},
                {"distance_m": 45000, "duration_s": 3600},
                {"distance_m": None, "duration_s": None},
            ],
        )

        self.assertEqual([item["name"] for item in ranked], ["Blitar", "Banyuwangi", "Jember"])

    def test_selected_osrm_route_is_drawn_on_map(self):
        class FakeMap:
            def __init__(self):
                self.path = None
                self.bounds = None

            def winfo_exists(self):
                return True

            def delete_all_path(self):
                pass

            def set_path(self, positions, **kwargs):
                self.path = (positions, kwargs)

            def fit_bounding_box(self, top_left, bottom_right):
                self.bounds = (top_left, bottom_right)

        class FakeMarker:
            def __init__(self):
                self.position = None

            def set_position(self, latitude, longitude):
                self.position = (latitude, longitude)

        map_widget = FakeMap()
        destination_marker = FakeMarker()
        statuses = []
        page = SimpleNamespace(
            _active_map_widget=map_widget,
            _pending_route_target={
                "id": 9,
                "name": "Jember",
                "route_color": "#2563EB",
            },
            _destination_markers={9: destination_marker},
            _cancel_map_fit=lambda: None,
            _set_route_status=lambda text: statuses.append(text),
            _format_route_distance=ComparisonPage._format_route_distance,
            _format_route_duration=ComparisonPage._format_route_duration,
        )

        ComparisonPage._draw_route(
            page,
            {
                "positions": [(-7.5, 112.2), (-8.2, 113.6)],
                "distance_m": 120000,
                "duration_s": 7200,
            },
        )

        self.assertEqual(map_widget.path[0], [(-7.5, 112.2), (-8.2, 113.6)])
        self.assertEqual(map_widget.path[1], {"color": "#2563EB", "width": 6})
        self.assertEqual(destination_marker.position, (-8.2, 113.6))
        self.assertEqual(map_widget.bounds, ((-7.5, 112.2), (-8.2, 113.6)))
        self.assertIn("Jember", statuses[0])

    def test_nearest_destination_gets_yellow_star_and_polygon_outline(self):
        class FakeCanvas:
            def __init__(self):
                self.items = []

            def itemconfigure(self, item, **kwargs):
                self.items.append((item, kwargs))

        class FakeMap:
            def __init__(self):
                self.canvas = FakeCanvas()
                self.markers = []

            def winfo_exists(self):
                return True

            def delete(self, marker):
                pass

            def set_marker(self, latitude, longitude, **kwargs):
                marker = SimpleNamespace(
                    position=(latitude, longitude),
                    options=kwargs,
                )
                self.markers.append(marker)
                return marker

        map_widget = FakeMap()
        polygons = {
            1: [SimpleNamespace(canvas_polygon="far")],
            2: [SimpleNamespace(canvas_polygon="nearest")],
        }
        page = SimpleNamespace(
            _active_map_widget=map_widget,
            _destination_markers={},
            _region_polygon_items=polygons,
            _nearest_region_id=None,
            WINNER_COLOR=ComparisonPage.WINNER_COLOR,
            WINNER_OUTLINE_COLOR=ComparisonPage.WINNER_OUTLINE_COLOR,
        )

        ComparisonPage._update_destination_markers(
            page,
            [
                {
                    "id": 2,
                    "name": "Jember",
                    "latitude": -8.2,
                    "longitude": 113.6,
                },
                {
                    "id": 1,
                    "name": "Banyuwangi",
                    "latitude": -8.3,
                    "longitude": 114.2,
                },
            ],
            2,
        )

        winner = map_widget.markers[0]
        self.assertEqual(winner.options["marker_color_circle"], ComparisonPage.WINNER_COLOR)
        self.assertIn("★ TERDEKAT", winner.options["text"])
        self.assertEqual(
            map_widget.canvas.items,
            [
                ("far", {"outline": COLORS["surface"], "width": 2}),
                ("nearest", {"outline": ComparisonPage.WINNER_COLOR, "width": 5}),
            ],
        )

    def test_colors_each_year_segment_by_direction_and_skips_missing_years(self):
        segments = _production_trend_segments(
            [0, 1, 2, 3, 4],
            [100, 120, 110, 110, None],
        )

        self.assertEqual(
            segments,
            [
                ((0, 100), (1, 120), COLORS["green_text"]),
                ((1, 120), (2, 110), COLORS["red_text"]),
                ((2, 110), (3, 110), COLORS["muted"]),
            ],
        )


if __name__ == "__main__":
    unittest.main()
