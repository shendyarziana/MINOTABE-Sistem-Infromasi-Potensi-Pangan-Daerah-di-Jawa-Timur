import asyncio
import sys
from datetime import timedelta


async def _read_current_position():
    from winrt.windows.devices.geolocation import (
        GeolocationAccessStatus,
        Geolocator,
    )

    access = await Geolocator.request_access_async()
    if access != GeolocationAccessStatus.ALLOWED:
        raise PermissionError(
            "Izin lokasi Windows tidak diberikan. Aktifkan Location Services "
            "atau pilih titik secara manual di peta."
        )

    locator = Geolocator()
    position = await locator.get_geoposition_async(
        timedelta(seconds=5),
        timedelta(seconds=15),
    )
    coordinate = position.coordinate
    point = coordinate.point.position
    return (
        float(point.latitude),
        float(point.longitude),
        float(coordinate.accuracy),
    )


def current_location():
    if sys.platform != "win32":
        raise RuntimeError("Pengambilan lokasi perangkat hanya tersedia di Windows.")
    try:
        return asyncio.run(_read_current_position())
    except asyncio.TimeoutError as error:
        raise TimeoutError(
            "Windows tidak memperoleh lokasi dalam 15 detik. "
            "Pilih titik secara manual di peta."
        ) from error
