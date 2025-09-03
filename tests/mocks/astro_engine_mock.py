"""
Astro Engine Mock Service
========================

Mock implementation of the Astro Engine API for local testing.
Returns ~2.3MB chart data as specified in TEST_PLAN.md Section 5.

Usage:
    python tests/mocks/astro_engine_mock.py
    
Endpoints:
    GET /api - Returns mock chart data (~2.3MB)
    GET /health - Health check endpoint
    
Author: Astro Ratan Development Team
Created: August 26, 2025
Purpose: Phase 4 Docker Infrastructure - Mock Services
"""

from flask import Flask, jsonify, request
import json
import time
from datetime import datetime

app = Flask(__name__)

# Generate mock chart data (~2.3MB as specified)
def generate_mock_chart_data(chart_type="natal"):
    """Generate mock astrological chart data with ~2.3MB size"""
    
    # Base chart structure
    chart_data = {
        "chart_type": chart_type,
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "calculation_method": "lahiri",
        
        # Planetary positions (detailed data)
        "planetary_positions": {
            "sun": {
                "sign": "Aries", "degree": 15.5, "minute": 30, "second": 45,
                "house": 1, "retrograde": False, "dignity": "exalted",
                "longitude": 15.512500, "latitude": 0.000167,
                "speed": 0.985556, "aspects": ["mars_trine", "jupiter_square"]
            },
            "moon": {
                "sign": "Cancer", "degree": 28.3, "minute": 18, "second": 12,
                "house": 4, "retrograde": False, "dignity": "own",
                "longitude": 118.305000, "latitude": 5.134722,
                "speed": 13.176389, "aspects": ["venus_conjunction", "saturn_opposition"]
            },
            "mars": {
                "sign": "Scorpio", "degree": 12.7, "minute": 42, "second": 36,
                "house": 8, "retrograde": False, "dignity": "own",
                "longitude": 222.710000, "latitude": -1.842500,
                "speed": 0.524167, "aspects": ["sun_trine", "mercury_sextile"]
            },
            "mercury": {
                "sign": "Gemini", "degree": 5.9, "minute": 54, "second": 18,
                "house": 3, "retrograde": True, "dignity": "own",
                "longitude": 65.905000, "latitude": 2.123611,
                "speed": -0.234722, "aspects": ["mars_sextile", "jupiter_opposition"]
            },
            "jupiter": {
                "sign": "Sagittarius", "degree": 21.1, "minute": 6, "second": 42,
                "house": 9, "retrograde": False, "dignity": "own",
                "longitude": 261.111667, "latitude": 0.567222,
                "speed": 0.203889, "aspects": ["sun_square", "mercury_opposition"]
            },
            "venus": {
                "sign": "Taurus", "degree": 18.4, "minute": 24, "second": 54,
                "house": 2, "retrograde": False, "dignity": "own",
                "longitude": 48.415000, "latitude": -0.892778,
                "speed": 1.025000, "aspects": ["moon_conjunction", "saturn_trine"]
            },
            "saturn": {
                "sign": "Capricorn", "degree": 9.8, "minute": 48, "second": 30,
                "house": 10, "retrograde": False, "dignity": "own",
                "longitude": 279.812500, "latitude": 1.456944,
                "speed": 0.084722, "aspects": ["moon_opposition", "venus_trine"]
            },
            "rahu": {
                "sign": "Virgo", "degree": 3.2, "minute": 12, "second": 0,
                "house": 6, "retrograde": True, "dignity": "neutral",
                "longitude": 153.200000, "latitude": 0.000000,
                "speed": -0.053056, "aspects": ["ketu_opposition"]
            },
            "ketu": {
                "sign": "Pisces", "degree": 3.2, "minute": 12, "second": 0,
                "house": 12, "retrograde": True, "dignity": "neutral",
                "longitude": 333.200000, "latitude": 0.000000,
                "speed": -0.053056, "aspects": ["rahu_opposition"]
            }
        },
        
        # House cusps and detailed house information
        "houses": {
            f"house_{i}": {
                "cusp_degree": 30 * (i-1) + (i * 3.5),
                "sign": ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
                        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"][i % 12],
                "lord": ["Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
                        "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter"][i % 12],
                "planets": ["Sun", "Moon"] if i == 1 else (["Mars"] if i == 8 else []),
                "significance": f"House {i} represents various life aspects and karmic influences",
                "strength": round(75.5 + (i * 2.3), 2)
            } for i in range(1, 13)
        },
        
        # Aspects and relationships
        "aspects": {
            "major_aspects": [
                {"from": "sun", "to": "mars", "type": "trine", "orb": 2.3, "strength": 85.4},
                {"from": "moon", "to": "venus", "type": "conjunction", "orb": 1.1, "strength": 92.7},
                {"from": "jupiter", "to": "sun", "type": "square", "orb": 3.8, "strength": 78.2},
                {"from": "saturn", "to": "moon", "type": "opposition", "orb": 4.2, "strength": 73.5},
                {"from": "mercury", "to": "mars", "type": "sextile", "orb": 2.9, "strength": 81.3}
            ],
            "minor_aspects": [
                {"from": "venus", "to": "jupiter", "type": "semi-sextile", "orb": 1.8, "strength": 65.2},
                {"from": "mars", "to": "saturn", "type": "semi-square", "orb": 2.1, "strength": 58.7}
            ]
        },
        
        # Divisional charts data
        "divisional_charts": {
            "d9_navamsa": {
                "chart_type": "navamsa",
                "planetary_positions": {
                    planet: {
                        "sign": ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
                               "Libra", "Scorpio", "Sagittarius"][hash(planet) % 9],
                        "degree": (hash(planet) * 7.3) % 30,
                        "house": (hash(planet) % 12) + 1
                    } for planet in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
                }
            },
            "d10_dashamsha": {
                "chart_type": "dashamsha",
                "planetary_positions": {
                    planet: {
                        "sign": ["Capricorn", "Aquarius", "Pisces", "Aries", "Taurus"][hash(planet) % 5],
                        "degree": (hash(planet) * 5.7) % 30,
                        "house": (hash(planet) % 12) + 1
                    } for planet in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
                }
            }
        }
    }
    
    # Add padding data to reach ~2.3MB
    padding_data = []
    for i in range(5000):  # Generate sufficient data to reach ~2.3MB
        padding_data.append({
            "calculation_step": i,
            "intermediate_longitude": i * 0.072,
            "adjustment_factor": i * 1.234567,
            "precision_data": f"detailed_calculation_step_{i}_with_extended_precision_data_" * 10,
            "ephemeris_data": {
                "julian_day": 2451545.0 + i,
                "delta_t": 64.184 + (i * 0.001),
                "nutation": {
                    "longitude": i * 0.0001,
                    "obliquity": i * 0.00005
                },
                "coordinates": {
                    "right_ascension": i * 0.25,
                    "declination": i * 0.15,
                    "distance": 1.0 + (i * 0.0001)
                }
            }
        })
    
    chart_data["calculation_details"] = padding_data
    chart_data["metadata"] = {
        "size_estimate_bytes": 2300000,
        "generation_time": time.time(),
        "total_data_points": len(padding_data),
        "precision_level": "high",
        "calculation_engine": "mock_vedic_engine_v1.0"
    }
    
    return chart_data

@app.route('/api', methods=['GET'])
def get_chart():
    """
    Main endpoint returning mock astrological chart data.
    
    Query Parameters:
        chart_type (optional): Type of chart (natal, transit, etc.)
        
    Returns:
        JSON: Mock chart data (~2.3MB)
    """
    chart_type = request.args.get('chart_type', 'natal')
    
    try:
        chart_data = generate_mock_chart_data(chart_type)
        
        # Log request for debugging
        print(f"[MOCK-ASTRO] Generated {chart_type} chart, size: ~{chart_data['metadata']['size_estimate_bytes']} bytes")
        
        return jsonify(chart_data)
        
    except Exception as e:
        print(f"[MOCK-ASTRO] Error generating chart: {str(e)}")
        return jsonify({"error": f"Chart generation failed: {str(e)}"}), 500

@app.route('/lahiri/natal', methods=['POST'])
def generate_natal_chart():
    """Endpoint matching real Astro Engine API for natal charts"""
    birth_data = request.json or {}
    print(f"[MOCK-ASTRO] Natal chart request with birth_data: {bool(birth_data)}")
    
    chart_data = generate_mock_chart_data("natal")
    chart_data["birth_data"] = birth_data
    
    return jsonify(chart_data)

@app.route('/lahiri/transit', methods=['POST'])
def generate_transit_chart():
    """Endpoint matching real Astro Engine API for transit charts"""
    transit_data = request.json or {}
    print(f"[MOCK-ASTRO] Transit chart request with data: {bool(transit_data)}")
    
    chart_data = generate_mock_chart_data("transit")
    chart_data["transit_data"] = transit_data
    
    return jsonify(chart_data)

@app.route('/lahiri/navamsa', methods=['POST'])
def generate_navamsa_chart():
    """Endpoint matching real Astro Engine API for D9 charts"""
    birth_data = request.json or {}
    print(f"[MOCK-ASTRO] D9/Navamsa chart request with birth_data: {bool(birth_data)}")
    
    chart_data = generate_mock_chart_data("navamsa")
    chart_data["birth_data"] = birth_data
    
    return jsonify(chart_data)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        "status": "healthy",
        "service": "astro_engine_mock",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "endpoints": ["/api", "/lahiri/natal", "/lahiri/transit", "/lahiri/navamsa", "/health"]
    })

@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found", "available_endpoints": ["/api", "/health"]}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error", "message": str(error)}), 500

if __name__ == '__main__':
    print("Starting Astro Engine Mock Service...")
    print("Endpoints available:")
    print("  GET  /api - Mock chart data (~2.3MB)")
    print("  POST /lahiri/natal - Natal chart generation")
    print("  POST /lahiri/transit - Transit chart generation") 
    print("  POST /lahiri/navamsa - D9/Navamsa chart generation")
    print("  GET  /health - Health check")
    print("Server running on http://localhost:5001")
    
    app.run(host='0.0.0.0', port=5001, debug=True)
