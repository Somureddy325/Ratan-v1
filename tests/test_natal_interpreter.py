import pytest
from app.services.chart_interpreter.natal_interpreter import NatalChartInterpreter

VALID_NATAL_CHART = {
    "ascendant": {
        "degrees": "5° 29' 0.51\"",
        "nakshatra": "Uttara Bhadrapada",
        "pada": 1,
        "sign": "Pisces"
    },
    "birth_details": {
        "birth_date": "1999-07-26",
        "birth_time": "22:00:00",
        "latitude": 15.8281,
        "longitude": 78.0373,
        "timezone_offset": 5.5
    },
    "house_signs": {
        "House 1": {"sign": "Pisces", "start_longitude": "330° 0' 0.00\""},
        "House 2": {"sign": "Aries", "start_longitude": "0° 0' 0.00\""},
        "House 3": {"sign": "Taurus", "start_longitude": "30° 0' 0.00\""},
        "House 4": {"sign": "Gemini", "start_longitude": "60° 0' 0.00\""},
        "House 5": {"sign": "Cancer", "start_longitude": "90° 0' 0.00\""},
        "House 6": {"sign": "Leo", "start_longitude": "120° 0' 0.00\""},
        "House 7": {"sign": "Virgo", "start_longitude": "150° 0' 0.00\""},
        "House 8": {"sign": "Libra", "start_longitude": "180° 0' 0.00\""},
        "House 9": {"sign": "Scorpio", "start_longitude": "210° 0' 0.00\""},
        "House 10": {"sign": "Sagittarius", "start_longitude": "240° 0' 0.00\""},
        "House 11": {"sign": "Capricorn", "start_longitude": "270° 0' 0.00\""},
        "House 12": {"sign": "Aquarius", "start_longitude": "300° 0' 0.00\""}
    },
    "notes": {
        "ayanamsa": "Lahiri",
        "ayanamsa_value": "23.851019",
        "chart_type": "Rasi",
        "house_system": "Whole Sign"
    },
    "planetary_positions": {
        "Jupiter": {
            "degrees": "9° 45' 3.14\"",
            "house": 2,
            "nakshatra": "Ashwini",
            "pada": 3,
            "retrograde": "",
            "sign": "Aries"
        },
        "Sun": {
            "degrees": "9° 24' 18.16\"",
            "house": 5,
            "nakshatra": "Pushya",
            "pada": 2,
            "retrograde": "",
            "sign": "Cancer"
        }
        # ... (rest of planets can be added for completeness)
    },
    "user_name": "Goutham Kadamuru"
}

def test_assert_valid_and_extract_metadata():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    interpreter.assert_valid()  # Should not raise
    metadata = interpreter.extract_metadata()
    assert metadata["ayanamsa"] == "Lahiri"
    assert metadata["chart_type"] == "Rasi"
    assert metadata["birth_date"] == "1999-07-26"
    assert metadata["latitude"] == 15.8281

def test_analyze_ascendant():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    result = interpreter.analyze_ascendant()
    assert result == (
        'Ascendant: Pisces, 5° 29\' 0.51", Nakshatra: Uttara Bhadrapada (Pada 1)'
    )

def test_analyze_houses():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    house_results = interpreter.analyze_houses()
    assert house_results["House 1"] == 'House 1: Pisces, starts at 330° 0\' 0.00"'
    assert house_results["House 2"] == 'House 2: Aries, starts at 0° 0\' 0.00"'

def test_analyze_planetary_positions():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    planet_results = interpreter.analyze_planetary_positions()
    assert planet_results["Sun"] == (
        'Sun: Cancer, House 5, 9° 24\' 18.16", Nakshatra: Pushya (Pada 2), Not retrograde'
    )
    assert planet_results["Jupiter"] == (
        'Jupiter: Aries, House 2, 9° 45\' 3.14", Nakshatra: Ashwini (Pada 3), Not retrograde'
    )

def test_synthesize_planets_with_houses_and_signs():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    synth_results = interpreter.synthesize_planets_with_houses_and_signs()
    assert synth_results["Sun"] == 'Sun: Cancer, House 5'
    assert synth_results["Jupiter"] == 'Jupiter: Aries, House 2'

def test_interpret_nakshatras():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    nakshatra_results = interpreter.interpret_nakshatras()
    assert nakshatra_results["Sun"] == 'Sun: Pushya (Pada 2)'
    assert nakshatra_results["Jupiter"] == 'Jupiter: Ashwini (Pada 3)'

def test_compute_dominant_planets():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    dominant = interpreter.compute_dominant_planets()
    expected = ', '.join(list(VALID_NATAL_CHART["planetary_positions"].keys())[:3])
    assert dominant == expected

def test_interpret_pipeline_and_console():
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    output = interpreter.interpret()
    # Print the interpreted output for comparison
    print("\nINTERPRETED OUTPUT:")
    import pprint
    pprint.pprint(output)
    # Check structure
    assert set(output.keys()) == {"metadata", "ascendant", "houses", "planetary_positions", "synthesis", "nakshatras", "dominant_planets"}
    # Spot check a few key values
    assert output["ascendant"].startswith("Ascendant: ")
    assert isinstance(output["houses"], dict)
    assert isinstance(output["planetary_positions"], dict)
    assert isinstance(output["synthesis"], dict)
    assert isinstance(output["nakshatras"], dict)
    assert isinstance(output["dominant_planets"], str)

if __name__ == "__main__":
    print("\n--- FINAL INTERPRETED NATAL CHART OUTPUT ---")
    interpreter = NatalChartInterpreter(VALID_NATAL_CHART)
    import pprint
    pprint.pprint(interpreter.interpret())

def test_assert_valid_missing_key():
    broken = dict(VALID_NATAL_CHART)
    broken.pop("ascendant")
    interpreter = NatalChartInterpreter(broken)
    with pytest.raises(ValueError) as exc:
        interpreter.assert_valid()
    assert "Missing required chart keys" in str(exc.value)
