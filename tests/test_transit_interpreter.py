import pytest
from app.services.chart_interpreter.transit_interpreter import TransitChartInterpreter

# Sample transit chart data (from user)
SAMPLE_TRANSIT_CHART = {
    "birth_details": {
        "birth_date": "2001-01-28",
        "birth_time": "17:10:30",
        "latitude": 14.422232,
        "longitude": 78.226341,
        "timezone_offset": 5.5
    },
    "natal_ascendant": {
        "degrees": "1° 3' 24.77\"",
        "nakshatra": "Punarvasu",
        "pada": 4,
        "sign": "Cancer"
    },
    "notes": {
        "ayanamsa": "Lahiri",
        "ayanamsa_value_birth": "23.872122",
        "ayanamsa_value_transit": "24.211676",
        "chart_type": "Transit",
        "house_system": "Whole Sign"
    },
    "transit_positions": {
        "Jupiter": {
            "degrees": "1° 13' 47.89\"",
            "house": 12,
            "nakshatra": "Mrigashira",
            "pada": 3,
            "retrograde": "",
            "sign": "Gemini"
        },
        "Ketu": {
            "degrees": "0° 50' 27.62\"",
            "house": 3,
            "nakshatra": "Uttara Phalguni",
            "pada": 2,
            "retrograde": "",
            "sign": "Virgo"
        },
        "Mars": {
            "degrees": "20° 48' 36.75\"",
            "house": 1,
            "nakshatra": "Ashlesha",
            "pada": 2,
            "retrograde": "",
            "sign": "Cancer"
        },
        "Mercury": {
            "degrees": "24° 4' 38.00\"",
            "house": 10,
            "nakshatra": "Bharani",
            "pada": 4,
            "retrograde": "",
            "sign": "Aries"
        },
        "Moon": {
            "degrees": "4° 29' 14.74\"",
            "house": 8,
            "nakshatra": "Dhanishta",
            "pada": 4,
            "retrograde": "",
            "sign": "Aquarius"
        },
        "Rahu": {
            "degrees": "0° 50' 27.62\"",
            "house": 9,
            "nakshatra": "Purva Bhadrapada",
            "pada": 4,
            "retrograde": "",
            "sign": "Pisces"
        },
        "Saturn": {
            "degrees": "5° 25' 5.15\"",
            "house": 9,
            "nakshatra": "Uttara Bhadrapada",
            "pada": 1,
            "retrograde": "",
            "sign": "Pisces"
        },
        "Sun": {
            "degrees": "5° 26' 12.71\"",
            "house": 11,
            "nakshatra": "Krittika",
            "pada": 3,
            "retrograde": "",
            "sign": "Taurus"
        },
        "Venus": {
            "degrees": "20° 7' 30.47\"",
            "house": 9,
            "nakshatra": "Revati",
            "pada": 2,
            "retrograde": "",
            "sign": "Pisces"
        }
    },
    "transit_time": "2025-05-20 10:09:07 UTC",
    "user_name": "Somasekhar reddy irikireddy"
}

# Dummy natal chart for init (not used in validation/metadata)
DUMMY_NATAL_CHART = {
    "birth_details": SAMPLE_TRANSIT_CHART["birth_details"],
    "planetary_positions": {
        "Jupiter": {"sign": "Aries", "house": 2, "nakshatra": "Ashwini"},
        "Sun": {"sign": "Cancer", "house": 5, "nakshatra": "Pushya"},
        "Moon": {"sign": "Leo", "house": 6, "nakshatra": "Magha"}
    }
}

def test_assert_valid_transit():
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, DUMMY_NATAL_CHART)
    interpreter.assert_valid()  # Should not raise

def test_extract_metadata_transit():
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, DUMMY_NATAL_CHART)
    meta = interpreter.extract_metadata()
    assert meta["ayanamsa"] == "Lahiri"
    assert meta["chart_type"] == "Transit"
    assert meta["transit_time"] == "2025-05-20 10:09:07 UTC"
    assert meta["user_name"] == "Somasekhar reddy irikireddy"

def test_analyze_planetary_positions_transit():
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, DUMMY_NATAL_CHART)
    positions = interpreter.analyze_planetary_positions()
    assert isinstance(positions, dict)
    assert "Jupiter" in positions
    assert positions["Jupiter"].startswith("Jupiter: ")
    # Spot check a planet
    assert "Gemini" in positions["Jupiter"]
    assert "House 12" in positions["Jupiter"]
    assert "Mrigashira" in positions["Jupiter"]
    assert "Not retrograde" in positions["Jupiter"]

def test_cross_match_planetary_positions():
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, DUMMY_NATAL_CHART)
    matches = interpreter.cross_match_planetary_positions()
    assert isinstance(matches, dict)
    # Jupiter should show both natal and transit
    assert "Jupiter" in matches
    assert "Natal in Aries" in matches["Jupiter"]
    assert "Transit in Gemini" in matches["Jupiter"]
    # Sun should show both natal and transit
    assert "Sun" in matches
    assert "Natal in Cancer" in matches["Sun"]
    assert "Transit in Taurus" in matches["Sun"]
    # Moon should show both natal and transit
    assert "Moon" in matches
    assert "Natal in Leo" in matches["Moon"]
    assert "Transit in Aquarius" in matches["Moon"]

def test_interpret_house_transits():
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, DUMMY_NATAL_CHART)
    house_transits = interpreter.interpret_house_transits()
    assert isinstance(house_transits, dict)
    # House 1 should have Mars
    assert 1 in house_transits
    assert "Mars" in house_transits[1]
    # House 9 should have Saturn, Venus, Rahu
    assert 9 in house_transits
    for planet in ["Saturn", "Venus", "Rahu"]:
        assert planet in house_transits[9]
    # A house with no planets
    empty_house = [h for h in range(1, 13) if "No major planets" in house_transits[h]]
    assert len(empty_house) > 0

def test_analyze_nakshatra_transits():
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, DUMMY_NATAL_CHART)
    nakshatras = interpreter.analyze_nakshatra_transits()
    assert isinstance(nakshatras, dict)
    assert "Jupiter" in nakshatras
    assert nakshatras["Jupiter"] == "Mrigashira (Pada 3)"
    assert "Sun" in nakshatras
    assert nakshatras["Sun"] == "Krittika (Pada 3)"

def test_detect_critical_transits():
    # Add Saturn and Rahu to natal chart for return detection
    natal_with_returns = dict(DUMMY_NATAL_CHART)
    natal_with_returns["planetary_positions"] = dict(DUMMY_NATAL_CHART["planetary_positions"])
    natal_with_returns["planetary_positions"]["Saturn"] = {"sign": "Pisces", "house": 9}
    natal_with_returns["planetary_positions"]["Rahu"] = {"sign": "Pisces", "house": 9}
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, natal_with_returns)
    events = interpreter.detect_critical_transits()
    assert isinstance(events, list)
    assert any("Saturn Return" in e for e in events)
    assert any("Rahu Return" in e for e in events)
    # Fallback if no returns
    no_return_natal = dict(DUMMY_NATAL_CHART)
    no_return_natal["planetary_positions"] = {"Saturn": {"sign": "Leo", "house": 6}, "Rahu": {"sign": "Leo", "house": 6}}
    interpreter2 = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, no_return_natal)
    events2 = interpreter2.detect_critical_transits()
    assert events2 == ["No major critical transits detected"]

def test_interpret_pipeline_and_console():
    natal_with_returns = dict(DUMMY_NATAL_CHART)
    natal_with_returns["planetary_positions"] = dict(DUMMY_NATAL_CHART["planetary_positions"])
    natal_with_returns["planetary_positions"]["Saturn"] = {"sign": "Pisces", "house": 9}
    natal_with_returns["planetary_positions"]["Rahu"] = {"sign": "Pisces", "house": 9}
    interpreter = TransitChartInterpreter(SAMPLE_TRANSIT_CHART, natal_with_returns)
    output = interpreter.interpret()
    print("\nINTERPRETED TRANSIT OUTPUT:")
    import pprint
    pprint.pprint(output)
    assert set(output.keys()) == {"metadata", "planetary_positions", "cross_match", "houses", "nakshatras", "critical_transits"}
    assert isinstance(output["metadata"], dict)
    assert isinstance(output["planetary_positions"], dict)
    assert isinstance(output["cross_match"], dict)
    assert isinstance(output["houses"], dict)
    assert isinstance(output["nakshatras"], dict)
    assert isinstance(output["critical_transits"], list)
