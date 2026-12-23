import json
import math
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class RoutingError(RuntimeError):
    pass


class OsrmRoutingService:
    BASE_URL = "https://router.project-osrm.org"
    TIMEOUT_SECONDS = 20

    def jarak_ke_banyak(self, asal, tujuan):
        if not tujuan:
            return []

        koordinat = [self._koordinat(asal)] + [
            self._koordinat(titik) for titik in tujuan
        ]
        daftar_koordinat = ";".join(
            f"{longitude:.7f},{latitude:.7f}"
            for latitude, longitude in koordinat
        )
        tujuan_index = ";".join(
            str(index) for index in range(1, len(koordinat))
        )
        query = urlencode({
            "sources": "0",
            "destinations": tujuan_index,
            "annotations": "distance,duration",
        })
        data = self._request_json(
            f"{self.BASE_URL}/table/v1/driving/{daftar_koordinat}?{query}"
        )

        jarak = data.get("distances")
        durasi = data.get("durations")
        if (
            not isinstance(jarak, list)
            or not isinstance(durasi, list)
            or len(jarak) != 1
            or len(durasi) != 1
            or not isinstance(jarak[0], list)
            or not isinstance(durasi[0], list)
            or len(jarak[0]) != len(tujuan)
            or len(durasi[0]) != len(tujuan)
        ):
            raise RoutingError("Respons jarak dari OSRM tidak lengkap.")

        return [
            {
                "distance_m": self._nilai_rute(jarak[0][index]),
                "duration_s": self._nilai_rute(durasi[0][index]),
            }
            for index in range(len(tujuan))
        ]

    def rute(self, asal, tujuan):
        asal_latitude, asal_longitude = self._koordinat(asal)
        tujuan_latitude, tujuan_longitude = self._koordinat(tujuan)
        koordinat = (
            f"{asal_longitude:.7f},{asal_latitude:.7f};"
            f"{tujuan_longitude:.7f},{tujuan_latitude:.7f}"
        )
        query = urlencode({
            "overview": "full",
            "geometries": "geojson",
            "steps": "false",
        })
        data = self._request_json(
            f"{self.BASE_URL}/route/v1/driving/{koordinat}?{query}"
        )
        routes = data.get("routes")
        if not isinstance(routes, list) or not routes:
            raise RoutingError("OSRM tidak menemukan rute untuk wilayah ini.")

        route = routes[0]
        if not isinstance(route, dict):
            raise RoutingError("OSRM mengembalikan data rute yang tidak valid.")
        geometry = route.get("geometry", {})
        coordinates = geometry.get("coordinates") if isinstance(geometry, dict) else None
        if not isinstance(coordinates, list) or len(coordinates) < 2:
            raise RoutingError("OSRM mengembalikan geometri rute yang tidak valid.")

        positions = []
        for coordinate in coordinates:
            if not isinstance(coordinate, list) or len(coordinate) < 2:
                raise RoutingError("OSRM mengembalikan titik rute yang tidak valid.")
            longitude, latitude = coordinate[:2]
            positions.append(self._koordinat((latitude, longitude)))

        distance = self._nilai_rute(route.get("distance"))
        duration = self._nilai_rute(route.get("duration"))
        if distance is None or duration is None:
            raise RoutingError("OSRM tidak mengembalikan jarak atau waktu rute.")
        return {
            "positions": positions,
            "distance_m": distance,
            "duration_s": duration,
        }

    def _request_json(self, url):
        request = Request(url, headers={"User-Agent": "MINOTABE/1.0"})
        try:
            with urlopen(request, timeout=self.TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            raise RoutingError(
                f"Server OSRM mengembalikan HTTP {error.code}."
            ) from error
        except URLError as error:
            raise RoutingError(
                f"Tidak dapat terhubung ke server OSRM: {error.reason}"
            ) from error
        except (
            HTTPException,
            OSError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as error:
            raise RoutingError(f"Gagal membaca respons OSRM: {error}") from error

        if not isinstance(payload, dict):
            raise RoutingError("Respons OSRM tidak memiliki format JSON yang valid.")
        if payload.get("code") != "Ok":
            message = payload.get("message") or payload.get("code") or "Kesalahan tidak diketahui"
            raise RoutingError(f"OSRM gagal menghitung rute: {message}.")
        return payload

    @staticmethod
    def _koordinat(value):
        try:
            latitude, longitude = (float(part) for part in value)
        except (OverflowError, TypeError, ValueError):
            raise RoutingError("Koordinat rute harus berupa pasangan latitude/longitude.") from None
        if (
            not math.isfinite(latitude)
            or not math.isfinite(longitude)
            or not -90 <= latitude <= 90
            or not -180 <= longitude <= 180
        ):
            raise RoutingError("Koordinat rute berada di luar rentang yang valid.")
        return latitude, longitude

    @staticmethod
    def _nilai_rute(value):
        if value is None:
            return None
        try:
            value = float(value)
        except (OverflowError, TypeError, ValueError):
            raise RoutingError("OSRM mengembalikan jarak atau waktu yang tidak valid.") from None
        if not math.isfinite(value) or value < 0:
            raise RoutingError("OSRM mengembalikan jarak atau waktu yang tidak valid.")
        return value
