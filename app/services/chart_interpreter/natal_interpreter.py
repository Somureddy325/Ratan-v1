class NatalChartInterpreter:
    def __init__(self, chart_data: dict):
        """
        Initialize the interpreter with natal chart data.
        :param chart_data: dict containing natal chart information
        """
        self.chart_data = chart_data

    def assert_valid(self):
        """
        Ensure that the chart data contains all required keys.
        Raises ValueError if any required key is missing.
        """
        required_top_keys = ["ascendant", "birth_details", "house_signs", "notes", "planetary_positions", "user_name"]
        missing = [k for k in required_top_keys if k not in self.chart_data]
        if missing:
            raise ValueError(f"Missing required chart keys: {', '.join(missing)}")
        # Check subkeys for ascendant
        ascendant_keys = ["sign", "degrees", "nakshatra", "pada"]
        missing_asc = [k for k in ascendant_keys if k not in self.chart_data["ascendant"]]
        if missing_asc:
            raise ValueError(f"Missing ascendant keys: {', '.join(missing_asc)}")
        # Check subkeys for notes
        notes_keys = ["ayanamsa", "ayanamsa_value", "chart_type", "house_system"]
        missing_notes = [k for k in notes_keys if k not in self.chart_data["notes"]]
        if missing_notes:
            raise ValueError(f"Missing notes keys: {', '.join(missing_notes)}")
        # Check planetary_positions structure
        if not isinstance(self.chart_data["planetary_positions"], dict):
            raise ValueError("planetary_positions must be a dict")
        for planet, pdata in self.chart_data["planetary_positions"].items():
            planet_keys = ["sign", "degrees", "house", "nakshatra", "pada", "retrograde"]
            missing_planet = [k for k in planet_keys if k not in pdata]
            if missing_planet:
                raise ValueError(f"Missing keys for planet {planet}: {', '.join(missing_planet)}")

    def extract_metadata(self):
        """
        Extract chart metadata such as ayanamsa, house system, etc.
        :return: dict with extracted metadata
        """
        notes = self.chart_data.get("notes", {})
        birth_details = self.chart_data.get("birth_details", {})
        return {
            "ayanamsa": notes.get("ayanamsa", ""),
            "ayanamsa_value": notes.get("ayanamsa_value", ""),
            "chart_type": notes.get("chart_type", ""),
            "house_system": notes.get("house_system", ""),
            "birth_date": birth_details.get("birth_date", ""),
            "birth_time": birth_details.get("birth_time", ""),
            "latitude": birth_details.get("latitude", ""),
            "longitude": birth_details.get("longitude", ""),
            "timezone_offset": birth_details.get("timezone_offset", "")
        }

    def analyze_ascendant(self):
        """
        Analyze the ascendant and generate a concise summary for LLM context.
        :return: string with ascendant analysis
        """
        asc = self.chart_data.get("ascendant", {})
        sign = asc.get("sign", "")
        degrees = asc.get("degrees", "")
        nakshatra = asc.get("nakshatra", "")
        pada = asc.get("pada", "")
        # Minimal, LLM-friendly summary
        summary = f"Ascendant: {sign}, {degrees}, Nakshatra: {nakshatra} (Pada {pada})"
        return summary

    def analyze_houses(self):
        """
        Analyze each house in the natal chart and generate concise summaries.
        :return: dict mapping house number (as string) to minimal LLM-friendly summary
        """
        house_signs = self.chart_data.get("house_signs", {})
        results = {}
        for house, info in house_signs.items():
            sign = info.get("sign", "")
            start_longitude = info.get("start_longitude", "")
            # Minimal, LLM-friendly summary for each house
            results[house] = f"{house}: {sign}, starts at {start_longitude}"
        return results

    def analyze_planetary_positions(self):
        """
        Interpret each planet's position in the natal chart.
        :return: dict mapping planet name to minimal LLM-friendly summary
        """
        planets = self.chart_data.get("planetary_positions", {})
        results = {}
        for planet, info in planets.items():
            sign = info.get("sign", "")
            house = info.get("house", "")
            degrees = info.get("degrees", "")
            nakshatra = info.get("nakshatra", "")
            pada = info.get("pada", "")
            retro = info.get("retrograde", "")
            retro_str = "Retrograde" if str(retro).upper() == "R" else "Not retrograde"
            summary = (
                f"{planet}: {sign}, House {house}, {degrees}, Nakshatra: {nakshatra} (Pada {pada}), {retro_str}"
            )
            results[planet] = summary
        return results

    def synthesize_planets_with_houses_and_signs(self):
        """
        Synthesize planetary influences based on house and sign placements.
        Returns ultra-minimal, LLM-optimized context for OpenAI Assistant API.
        :return: dict mapping planet name to string: '{planet}: {sign}, House {house}'
        """
        planets = self.chart_data.get("planetary_positions", {})
        result = {}
        for planet, info in planets.items():
            sign = info.get("sign", "")
            house = info.get("house", "")
            result[planet] = f"{planet}: {sign}, House {house}"
        return result

    def interpret_nakshatras(self):
        """
        Interpret the nakshatras for each planet.
        Returns ultra-minimal, LLM-optimized context: '{planet}: {nakshatra} (Pada {pada})'
        :return: dict mapping planet name to string
        """
        planets = self.chart_data.get("planetary_positions", {})
        result = {}
        for planet, info in planets.items():
            nakshatra = info.get("nakshatra", "")
            pada = info.get("pada", "")
            result[planet] = f"{planet}: {nakshatra} (Pada {pada})"
        return result

    def compute_dominant_planets(self):
        """
        Compute the dominant planetary energies in the chart.
        Returns ultra-minimal, LLM-optimized context: comma-separated top 3 planets.
        :return: string
        """
        planets = list(self.chart_data.get("planetary_positions", {}).keys())
        dominant = planets[:3]
        return ", ".join(dominant)

    def interpret(self):
        """
        Run the full interpretation pipeline and return a structured result.
        :return: dict containing all interpretation steps
        """
        return {
            "metadata": self.extract_metadata(),
            "ascendant": self.analyze_ascendant(),
            "houses": self.analyze_houses(),
            "planetary_positions": self.analyze_planetary_positions(),
            "synthesis": self.synthesize_planets_with_houses_and_signs(),
            "nakshatras": self.interpret_nakshatras(),
            "dominant_planets": self.compute_dominant_planets(),
        }
