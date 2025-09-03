# Universal chart data normalizer for Astro Ratan

def normalize_chart_data(raw):
    """
    Normalize any chart data (from DB, Astro Engine, etc.) to the canonical format expected by the interpreter:
        {
            "planets": list,
            "houses": list,
            "ascendant": dict or None
        }
    Handles a variety of source formats robustly.
    """
    print("[DEBUG] normalize_chart_data input:", raw)
    # Already normalized
    if "planets" in raw and "houses" in raw and "ascendant" in raw:
        print("[DEBUG] Already normalized format detected.")
        return {
            "planets": raw.get("planets") or [],
            "houses": raw.get("houses") or [],
            "ascendant": raw.get("ascendant")
        }

    # Astro Engine format: planetary_positions, house_signs, ascendant
    if "planetary_positions" in raw and "house_signs" in raw:
        print("[DEBUG] Astro Engine format detected.")
        planets = [
            {"name": k, **v} for k, v in raw["planetary_positions"].items()
        ]
        houses = [
            {"name": k, **v} for k, v in raw["house_signs"].items()
        ]
        ascendant = raw.get("ascendant") or raw.get("natal_ascendant")
        return {
            "planets": planets,
            "houses": houses,
            "ascendant": ascendant
        }

    # DB/Transit format: notes, birth_details, natal_ascendant, etc.
    # Only treat as this format if 'birth_details' is present and NOT 'transit_positions' or 'planetary_positions'.
    if "notes" in raw and "birth_details" in raw and not ("transit_positions" in raw or "planetary_positions" in raw):
        print("[DEBUG] DB/Transit format detected.")
        planets = []
        houses = []
        if "planetary_positions" in raw:
            planets = [
                {"name": k, **v} for k, v in raw["planetary_positions"].items()
            ]
        elif "planets" in raw:
            planets = raw["planets"]
        if "house_signs" in raw:
            houses = [
                {"name": k, **v} for k, v in raw["house_signs"].items()
            ]
        elif "houses" in raw:
            houses = raw["houses"]
        ascendant = raw.get("ascendant") or raw.get("natal_ascendant")
        return {
            "planets": planets,
            "houses": houses,
            "ascendant": ascendant
        }

    # --- NEW: Handle transit chart DB wrapper format ---
    if "chart_data" in raw and isinstance(raw["chart_data"], dict):
        print("[DEBUG] Unwrapping 'chart_data' from transit chart DB format.")
        return normalize_chart_data(raw["chart_data"])

    # Transit chart direct format: transit_positions or planetary_positions, natal_ascendant
    if "transit_positions" in raw or "planetary_positions" in raw:
        print("[DEBUG] Transit chart direct format detected.")
        positions = raw.get("transit_positions") or raw.get("planetary_positions") or {}
        planets = [
            {"name": k, **v} for k, v in positions.items()
        ]
        ascendant = raw.get("natal_ascendant") or raw.get("ascendant")
        return {
            "planets": planets,
            "houses": [],
            "ascendant": ascendant
        }

    # Fallback: empty structure
    print("[DEBUG] Fallback: returning empty structure.")
    return {
        "planets": [],
        "houses": [],
        "ascendant": None
    }
