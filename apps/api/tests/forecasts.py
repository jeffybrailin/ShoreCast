from datetime import datetime, timedelta


def times(count: int = 12):
    start = datetime(2026, 12, 15, 6, 0)
    return [(start + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(count)]


def marine(wave: float = 0.6, count: int = 12) -> dict:
    stamps = times(count)
    return {
        "ok": True,
        "_source": "open-meteo",
        "_fetched_at": "2026-12-15T06:00:00+00:00",
        "hourly": {
            "time": stamps,
            "wave_height": [wave] * count,
            "wave_period": [8.0] * count,
            "wave_direction": [90] * count,
            "swell_wave_height": [0.3] * count,
            "ocean_current_velocity": [0.1] * count,
            "sea_level_height_msl": [0.4, 0.2, 0.5] + [0.4] * (count - 3),
        },
    }


def weather(count: int = 12) -> dict:
    stamps = times(count)
    return {
        "ok": True,
        "_source": "open-meteo",
        "_fetched_at": "2026-12-15T06:00:00+00:00",
        "hourly": {
            "time": stamps,
            "uv_index": [2.0] * count,
            "temperature_2m": [28.0] * count,
            "wind_speed_10m": [8.0] * count,
            "wind_direction_10m": [90] * count,
            "wind_gusts_10m": [12.0] * count,
            "precipitation": [0.0] * count,
        },
    }
