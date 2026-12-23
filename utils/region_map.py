import json
import re
import unicodedata
from functools import lru_cache


DECLINE_COLOR = "#B91C1C"
MILD_DECLINE_COLOR = "#F59E0B"
NEUTRAL_COLOR = "#F1F5F9"
GROWTH_COLOR = "#15803D"
NO_DATA_COLOR = "#94A3B8"


def normalize_boundary_name(value):
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"^(?:kabupaten|kab)\.?\s+", "", value.casefold().strip())
    return re.sub(r"[^a-z0-9]", "", value)


def region_boundary_candidates(name, region_type):
    normalized = normalize_boundary_name(name)
    if region_type == "kota":
        city_name = normalized[4:] if normalized.startswith("kota") else normalized
        return ("kota" + city_name, city_name)
    return (normalized,)


def get_region_rings(boundaries, name, region_type):
    key = get_region_boundary_key(boundaries, name, region_type)
    return boundaries.get(key, []) if key is not None else []


def region_label_position(rings):
    if not rings:
        return None

    ring = max(rings, key=lambda points: abs(_ring_double_area(points)))
    if len(ring) < 3:
        return None

    double_area = 0.0
    weighted_latitude = 0.0
    weighted_longitude = 0.0
    for (lat1, lon1), (lat2, lon2) in _ring_edges(ring):
        cross = lon1 * lat2 - lon2 * lat1
        double_area += cross
        weighted_longitude += (lon1 + lon2) * cross
        weighted_latitude += (lat1 + lat2) * cross

    if abs(double_area) > 1e-12:
        centroid = (
            weighted_latitude / (3 * double_area),
            weighted_longitude / (3 * double_area),
        )
        if _point_in_ring(centroid, ring):
            return centroid

    return _widest_scanline_position(ring)


def _ring_edges(ring):
    points = list(ring)
    if points[0] != points[-1]:
        points.append(points[0])
    return zip(points, points[1:])


def _ring_double_area(ring):
    return sum(
        lon1 * lat2 - lon2 * lat1
        for (lat1, lon1), (lat2, lon2) in _ring_edges(ring)
    )


def _point_in_ring(point, ring):
    latitude, longitude = point
    inside = False
    for (lat1, lon1), (lat2, lon2) in _ring_edges(ring):
        if (lat1 > latitude) != (lat2 > latitude):
            crossing_longitude = (
                (lon2 - lon1) * (latitude - lat1) / (lat2 - lat1) + lon1
            )
            if longitude < crossing_longitude:
                inside = not inside
    return inside


def _widest_scanline_position(ring):
    minimum_latitude = min(point[0] for point in ring)
    maximum_latitude = max(point[0] for point in ring)
    best_position = None
    widest_interval = 0.0

    for step in range(1, 20):
        latitude = minimum_latitude + (
            (maximum_latitude - minimum_latitude) * step / 20
        )
        intersections = []
        for (lat1, lon1), (lat2, lon2) in _ring_edges(ring):
            if (lat1 <= latitude < lat2) or (lat2 <= latitude < lat1):
                longitude = lon1 + (
                    (latitude - lat1) * (lon2 - lon1) / (lat2 - lat1)
                )
                intersections.append(longitude)
        intersections.sort()

        for left, right in zip(intersections[::2], intersections[1::2]):
            if right - left > widest_interval:
                widest_interval = right - left
                best_position = (latitude, (left + right) / 2)

    return best_position


def get_region_boundary_key(boundaries, name, region_type):
    for candidate in region_boundary_candidates(name, region_type):
        if candidate in boundaries:
            return candidate
    return None


@lru_cache(maxsize=1)
def load_region_boundaries(path):
    with open(path, encoding="utf-8") as source:
        data = json.load(source)
    features = data.get("features") if isinstance(data, dict) else None
    if not isinstance(features, list):
        raise ValueError("GeoJSON batas wilayah tidak memiliki daftar features.")

    boundaries = {}
    for feature in features:
        properties = feature.get("properties", {})
        name = properties.get("shapeName")
        geometry = feature.get("geometry")
        if not name or not isinstance(geometry, dict):
            continue

        geometry_type = geometry.get("type")
        coordinates = geometry.get("coordinates")
        if geometry_type == "Polygon":
            polygons = [coordinates]
        elif geometry_type == "MultiPolygon":
            polygons = coordinates
        else:
            continue

        key = normalize_boundary_name(name)
        for polygon in polygons:
            if not polygon:
                continue
            outer_ring = polygon[0]
            if len(outer_ring) < 4:
                continue
            points = [(coordinate[1], coordinate[0]) for coordinate in outer_ring]
            boundaries.setdefault(key, []).append(points)
    return boundaries


def production_change_percent(initial, final):
    if initial is None or final is None or initial <= 0:
        return None
    return (final - initial) / initial * 100


def _interpolate_color(start, end, amount):
    start_rgb = tuple(int(start[index:index + 2], 16) for index in (1, 3, 5))
    end_rgb = tuple(int(end[index:index + 2], 16) for index in (1, 3, 5))
    rgb = tuple(round(first + (last - first) * amount) for first, last in zip(start_rgb, end_rgb))
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def trend_color(change_percent):
    if change_percent is None:
        return NO_DATA_COLOR
    bounded = max(-15.0, min(15.0, change_percent))
    if bounded <= -7.5:
        return _interpolate_color(
            DECLINE_COLOR, MILD_DECLINE_COLOR, (bounded + 15.0) / 7.5
        )
    if bounded < 0:
        return _interpolate_color(
            MILD_DECLINE_COLOR, NEUTRAL_COLOR, (bounded + 7.5) / 7.5
        )
    return _interpolate_color(NEUTRAL_COLOR, GROWTH_COLOR, bounded / 15.0)
