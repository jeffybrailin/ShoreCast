from services.windows import build_live_report


def test_local_forecast_fallback_links_to_issuers_without_claiming_an_all_clear():
    report = build_live_report({"id": "test", "name": "Test beach", "lat": 13.05, "lon": 80.28}, {}, {})
    quality = report["quality"]
    assert report["available"] is False
    assert report["official_advisories"] == []
    assert quality["official_advisory"] == "unavailable"
    assert "A missing official advisory does not mean the water is clear." in quality["limitations"]
    expected = {
        "https://incois.gov.in/site/services/hwa.jsp",
        "https://mausam.imd.gov.in/responsive/coastal_forecast.php",
    }
    assert {link["url"] for link in quality["official_links"]} == expected
    assert report["official_links"] == quality["official_links"]
