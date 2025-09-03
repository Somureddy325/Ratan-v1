class TransitChartInterpreter:
    def __init__(self, transit_chart: dict, natal_chart: dict):
        """
        Initialize the interpreter with transit and natal chart data.
        :param transit_chart: dict containing transit chart information
        :param natal_chart: dict containing natal chart information
        """
        self.transit_chart = transit_chart
        self.natal_chart = natal_chart

    def assert_valid(self):
        """
        Ensure that both transit and natal charts contain all required keys.
        Raises ValueError if any required key is missing.
        """
        required_transit_keys = [
            "birth_details", "natal_ascendant", "notes", "transit_positions", "transit_time", "user_name"
        ]
        for key in required_transit_keys:
            if key not in self.transit_chart:
                raise ValueError(f"Missing key in transit_chart: {key}")
        # Check subkeys in birth_details
        for subkey in ["birth_date", "birth_time", "latitude", "longitude", "timezone_offset"]:
            if subkey not in self.transit_chart["birth_details"]:
                raise ValueError(f"Missing {subkey} in transit_chart['birth_details']")
        # Check subkeys in natal_ascendant
        for subkey in ["degrees", "nakshatra", "pada", "sign"]:
            if subkey not in self.transit_chart["natal_ascendant"]:
                raise ValueError(f"Missing {subkey} in transit_chart['natal_ascendant']")
        # Check subkeys in notes
        for subkey in ["ayanamsa", "ayanamsa_value_birth", "ayanamsa_value_transit", "chart_type", "house_system"]:
            if subkey not in self.transit_chart["notes"]:
                raise ValueError(f"Missing {subkey} in transit_chart['notes']")
        # Check at least Sun and Moon in transit_positions
        for planet in ["Sun", "Moon"]:
            if planet not in self.transit_chart["transit_positions"]:
                raise ValueError(f"Missing {planet} in transit_chart['transit_positions']")
        # Optionally, validate natal_chart as well (if needed)

    def extract_metadata(self):
        """
        Extract transit-specific metadata for LLM context. Birth details should be fetched from natal chart if needed.
        :return: dict with extracted metadata
        """
        notes = self.transit_chart.get("notes", {})
        return {
            "ayanamsa": notes.get("ayanamsa", ""),
            "ayanamsa_value_birth": notes.get("ayanamsa_value_birth", ""),
            "ayanamsa_value_transit": notes.get("ayanamsa_value_transit", ""),
            "chart_type": notes.get("chart_type", ""),
            "house_system": notes.get("house_system", ""),
            "transit_time": self.transit_chart.get("transit_time", ""),
            "user_name": self.transit_chart.get("user_name", "")
        }

    def analyze_planetary_positions(self):
        """
        Summarize planetary positions in the transit chart for LLM context.
        :return: dict mapping planet name to minimal summary string
        """
        results = {}
        positions = self.transit_chart.get("transit_positions", {})
        for planet, pdata in positions.items():
            sign = pdata.get("sign", "")
            house = pdata.get("house", "")
            degrees = pdata.get("degrees", "")
            nakshatra = pdata.get("nakshatra", "")
            pada = pdata.get("pada", "")
            retro = pdata.get("retrograde", "")
            retro_str = "Retrograde" if retro and retro.lower() == "true" else "Not retrograde"
            summary = f"{planet}: {sign}, House {house}, {degrees}, Nakshatra: {nakshatra} (Pada {pada}), {retro_str}"
            results[planet] = summary
        return results

    def cross_match_planetary_positions(self):
        """
        For each planet, compare natal and transit positions and summarize the shift.
        :return: dict mapping planet name to minimal cross-impact summary
        """
        results = {}
        natal_positions = self.natal_chart.get("planetary_positions", {})
        transit_positions = self.transit_chart.get("transit_positions", {})
        for planet, tdata in transit_positions.items():
            ndata = natal_positions.get(planet)
            if ndata:
                n_sign = ndata.get("sign", "?")
                n_house = ndata.get("house", "?")
                n_nakshatra = ndata.get("nakshatra", "?")
                t_sign = tdata.get("sign", "?")
                t_house = tdata.get("house", "?")
                t_nakshatra = tdata.get("nakshatra", "?")
                summary = (
                    f"{planet}: Natal in {n_sign} (House {n_house}, Nakshatra: {n_nakshatra}), "
                    f"Transit in {t_sign} (House {t_house}, Nakshatra: {t_nakshatra})"
                )
            else:
                summary = f"{planet}: No natal data available. Transit in {tdata.get('sign', '?')} (House {tdata.get('house', '?')})"
            results[planet] = summary
        return results

    def detect_critical_transits(self):
        """
        Detect important transit events (e.g., Saturn return, Rahu-Ketu shifts).
        :return: list of detected critical transit events
        """
        events = []
        natal = self.natal_chart.get("planetary_positions", {})
        transit = self.transit_chart.get("transit_positions", {})
        # Saturn Return
        if "Saturn" in natal and "Saturn" in transit:
            n_sign = natal["Saturn"].get("sign")
            t_sign = transit["Saturn"].get("sign")
            n_house = natal["Saturn"].get("house", "?")
            if n_sign and t_sign and n_sign == t_sign:
                events.append(f"Saturn Return: Saturn transiting natal Saturn ({t_sign}, House {n_house})")
        # Rahu/Ketu Return
        for node in ["Rahu", "Ketu"]:
            if node in natal and node in transit:
                n_sign = natal[node].get("sign")
                t_sign = transit[node].get("sign")
                n_house = natal[node].get("house", "?")
                if n_sign and t_sign and n_sign == t_sign:
                    events.append(f"{node} Return: {node} transiting natal {node} ({t_sign}, House {n_house})")
        if not events:
            events.append("No major critical transits detected")
        return events

    def interpret_house_transits(self):
        """
        For each house (1-12), list which planets are transiting it and summarize.
        :return: dict mapping house number to summary string
        """
        results = {}
        positions = self.transit_chart.get("transit_positions", {})
        # Build a mapping from house to planets
        house_to_planets = {i: [] for i in range(1, 13)}
        house_to_sign = {}
        for planet, pdata in positions.items():
            house = pdata.get("house")
            sign = pdata.get("sign", "")
            if isinstance(house, int) and 1 <= house <= 12:
                house_to_planets[house].append((planet, sign))
                house_to_sign[house] = sign  # Last planet's sign for house (not perfect, but minimal)
        for house in range(1, 13):
            planets = house_to_planets[house]
            if planets:
                planet_names = ", ".join([f"{p} ({s})" for p, s in planets])
                results[house] = f"{planet_names} transiting House {house}"
            else:
                results[house] = f"No major planets transiting House {house}"
        return results

    def analyze_nakshatra_transits(self):
        """
        Summarize Nakshatra and Pada for each planet in transit.
        :return: dict mapping planet name to 'Nakshatra (Pada X)'
        """
        results = {}
        positions = self.transit_chart.get("transit_positions", {})
        for planet, pdata in positions.items():
            nakshatra = pdata.get("nakshatra", "")
            pada = pdata.get("pada", "")
            results[planet] = f"{nakshatra} (Pada {pada})"
        return results

    def generate_daily_guidance(self):
        """
        Generate concise daily guidance based on cross-impact and transits.
        :return: string with daily guidance
        """
        pass

    def interpret(self):
        """
        Run the full transit interpretation pipeline and return a structured result.
        :return: dict containing all interpretation steps
        """
        self.assert_valid()
        return {
            "metadata": self.extract_metadata(),
            "planetary_positions": self.analyze_planetary_positions(),
            "cross_match": self.cross_match_planetary_positions(),
            "houses": self.interpret_house_transits(),
            "nakshatras": self.analyze_nakshatra_transits(),
            "critical_transits": self.detect_critical_transits(),
        }
