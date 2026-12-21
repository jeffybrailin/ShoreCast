from config import get_settings

FORECAST_LABELS = {
    "SAFE": "favourable forecast",
    "CAUTION": "mixed forecast",
    "DANGER": "unfavourable forecast",
    "CRITICAL": "poor forecast",
    "PARTIAL": "incomplete forecast",
}


def calculate_suitability_score(
    wave_height: float,
    uv_index: float,
    tide_level: float = 0.5,
    alert_severity: str = "LOW",
    wind_speed: float = 0.0,
) -> dict:
    """
    Multi-variable coastal suitability score (0-100).
    100 = perfectly safe, 0 = extremely dangerous.
    """
    settings = get_settings()

    # Normalize wave height (0=calm, 1=dangerous; threshold 4m)
    wave_norm = min(wave_height / 4.0, 1.0)
    wave_score = 1.0 - wave_norm

    # Normalize UV index (0=safe, 1=extreme; threshold 11)
    uv_norm = min(uv_index / 11.0, 1.0)
    uv_score = 1.0 - uv_norm

    # Normalize tide (0=low safe, 1=high dangerous; 0-5m range)
    tide_norm = min(tide_level / 5.0, 1.0)
    tide_score = 1.0 - tide_norm

    # Alert penalty
    alert_penalties = {"LOW": 0.0, "MEDIUM": 0.15, "HIGH": 0.35, "CRITICAL": 0.60}
    alert_penalty = alert_penalties.get(alert_severity, 0.0)

    # Weighted composite
    raw_score = (
        settings.suitability_wave_weight * wave_score +
        settings.suitability_uv_weight   * uv_score   +
        settings.suitability_tide_weight * tide_score  +
        settings.suitability_alert_weight * (1.0 - alert_penalty)
    )

    final_score = max(0.0, min(100.0, raw_score * 100))

    if final_score >= 75:
        category = "SAFE"
        color = "#0ea5e9"
    elif final_score >= 50:
        category = "CAUTION"
        color = "#f97316"
    elif final_score >= 25:
        category = "DANGER"
        color = "#dc2626"
    else:
        category = "CRITICAL"
        color = "#7c3aed"

    return {
        "score": round(final_score, 1),
        "category": category,
        "color": color,
        "components": {
            "wave_height_m": wave_height,
            "uv_index": uv_index,
            "tide_level_m": tide_level,
            "alert_severity": alert_severity,
            "wind_speed_kmh": wind_speed,
        },
    }


def score_present_readings(
    wave_height: float,
    uv_index: float | None = None,
    tide_level: float | None = None,
    wind_speed: float | None = None,
) -> dict:
    """Score only the readings that exist. Missing values are not treated as zero."""
    settings = get_settings()
    parts = []
    wave_norm = min(max(wave_height, 0.0) / 4.0, 1.0)
    parts.append((settings.suitability_wave_weight, 1.0 - wave_norm))
    missing = []
    if uv_index is None:
        missing.append("uv")
    else:
        uv_norm = min(max(uv_index, 0.0) / 11.0, 1.0)
        parts.append((settings.suitability_uv_weight, 1.0 - uv_norm))
    if tide_level is None:
        missing.append("sea_level")
    else:
        tide_norm = min(max(tide_level, 0.0) / 5.0, 1.0)
        parts.append((settings.suitability_tide_weight, 1.0 - tide_norm))
    if wind_speed is None:
        missing.append("wind")
    parts.append((settings.suitability_alert_weight, 1.0))
    weight = sum(item[0] for item in parts) or 1.0
    raw = sum(item[0] * item[1] for item in parts) / weight
    final_score = max(0.0, min(100.0, raw * 100))
    if final_score >= 75:
        category = "SAFE"
        color = "#0ea5e9"
    elif final_score >= 50:
        category = "CAUTION"
        color = "#f97316"
    elif final_score >= 25:
        category = "DANGER"
        color = "#dc2626"
    else:
        category = "CRITICAL"
        color = "#7c3aed"
    return {
        "score": round(final_score, 1),
        "category": category,
        "color": color,
        "missing": missing,
        "components": {
            "wave_height_m": wave_height,
            "uv_index": uv_index,
            "tide_level_m": tide_level,
            "alert_severity": "LOW",
            "wind_speed_kmh": wind_speed,
        },
    }


def classify_anomaly(
    current_wave: float,
    baseline_wave: float,
    threshold_multiplier: float = 2.0
) -> bool:
    """Detect sudden wave surge anomaly for Sentinel Agent."""
    return current_wave > (baseline_wave * threshold_multiplier) or current_wave > 4.0
