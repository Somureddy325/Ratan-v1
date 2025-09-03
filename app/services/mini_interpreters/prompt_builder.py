from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)

def build_natal_prompt(chart_data: Dict[str, Any]) -> str:
    """
    Build a structured prompt for precomputing a natal chart (D1) interpretation, ensuring all planets and houses are included to avoid data loss.
    
    Args:
        chart_data: Dictionary containing chart information
        
    Returns:
        Formatted prompt string for GPT-4o-mini
    """
    print("this is",chart_data)
    try:
        # Extract chart components
        planetary_positions_data = chart_data.get("planetary_positions", {})
        ascendant = chart_data.get("ascendant", {})
        house_signs_data = chart_data.get("house_signs", {})
        birth_details = chart_data.get("birth_details", {})
        notes = chart_data.get("notes", {})
        user_name = chart_data.get("user_name", "")
        
        # Validate all planets are present
        required_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
        missing_planets = [planet for planet in required_planets if planet not in planetary_positions_data]
        if missing_planets:
            logger.warning(f"Missing planets in chart data: {missing_planets}. Adding placeholders to ensure completeness.")
            for planet in missing_planets:
                planetary_positions_data[planet] = {
                    "sign": "Unknown",
                    "degrees": "0°0'",
                    "house": "Unknown",
                    "retrograde": "",
                    "nakshatra": "",
                    "pada": ""
                }
        
        prompt_lines = [
            "You are an expert Vedic astrologer with deep knowledge of house lords, nakshatras, padas, aspects, conjunctions, and divisional charts. Precompute a detailed interpretation of the following natal chart (D1) for a downstream assistant answering specific questions (e.g., Ketu’s placement, career, relationships). Provide a precise, granular analysis, referencing exact details (degrees, nakshatras, padas, retrogrades, house lords, aspects, conjunctions, nakshatra rulers, Rahu-Ketu axis). Avoid generic statements—every insight must tie to specific chart elements (e.g., 'Ketu at 2°36' in Dhanishta pada 3' instead of 'spiritual nature'). Ensure ALL planets (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) and ALL 12 houses are fully analyzed to prevent data loss.",
            "",
            "=== CHART DETAILS ===",
            ""
        ]
        
        if user_name:
            prompt_lines.extend([f"Chart for: {user_name}", ""])
        
        if notes:
            ayanamsa = notes.get("ayanamsa", "")
            chart_type = notes.get("chart_type", "")
            house_system = notes.get("house_system", "")
            if ayanamsa or chart_type or house_system:
                prompt_lines.append("Chart Specifications:")
                if chart_type:
                    prompt_lines.append(f"- Chart Type: {chart_type}")
                if ayanamsa:
                    prompt_lines.append(f"- Ayanamsa: {ayanamsa}")
                if house_system:
                    prompt_lines.append(f"- House System: {house_system}")
                prompt_lines.append("")
        
        if ascendant:
            asc_sign = ascendant.get("sign", "Unknown")
            asc_degree_str = ascendant.get("degrees", "0.00°")
            asc_nakshatra = ascendant.get("nakshatra", "")
            asc_pada = ascendant.get("pada", "")
            prompt_lines.extend([
                "Ascendant (Lagna):",
                f"- Sign: {asc_sign}, Exact Degrees: {asc_degree_str} (1st House)",
                f"- Nakshatra: {asc_nakshatra} (Pada {asc_pada})" if asc_pada else f"- Nakshatra: {asc_nakshatra}",
                ""
            ])
        
        if planetary_positions_data:
            prompt_lines.append("Planetary Positions:")
            for planet_name in required_planets:
                planet_data = planetary_positions_data.get(planet_name, {})
                sign = planet_data.get("sign", "Unknown")
                degree_str = planet_data.get("degrees", "0.00°")
                house = planet_data.get("house", "Unknown")
                retrograde_status = "Retrograde" if planet_data.get("retrograde", "").upper() == "R" else "Direct"
                nakshatra = planet_data.get("nakshatra", "")
                pada = planet_data.get("pada", "")
                house_str = f"{house}th" if isinstance(house, int) else house
                line = f"- {planet_name}: Sign: {sign}, Exact Degrees: {degree_str}, House: {house_str}, Status: {retrograde_status}"
                if nakshatra:
                    line += f", Nakshatra: {nakshatra} (Pada {pada})" if pada else f", Nakshatra: {nakshatra}"
                prompt_lines.append(line)
            prompt_lines.append("")
        
        if house_signs_data:
            prompt_lines.append("House Cusps:")
            for i in range(1, 13):
                house_info = house_signs_data.get(f"House {i}", {})
                sign = house_info.get("sign", "Unknown")
                degree_str = house_info.get("degree", "0.00°")
                nakshatra = house_info.get("nakshatra", "")
                line = f"- House {i}: Sign: {sign}, Exact Degrees: {degree_str}"
                if nakshatra:
                    line += f", Nakshatra: {nakshatra}"
                prompt_lines.append(line)
            prompt_lines.append("")
        
        prompt_lines.extend([
            "=== INTERPRETATION INSTRUCTIONS ===",
            "",
            "Provide a precomputed Vedic interpretation in JSON format to serve as context for a downstream assistant answering specific questions (e.g., Ketu’s placement, career, relationships). Ensure ALL planets (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) and ALL 12 houses are fully included to prevent data loss. Include these sections:",
            "- **planetary_analysis**: Object with keys for each planet (e.g., 'Ketu': 'Ketu at 2°36' in Aquarius, Dhanishta pada 3, 11th house, direct, aspects 5th house containing Rahu/Mars/Jupiter/Saturn, nakshatra ruled by Mars at 5°36' in Leo, suggests spiritual detachment in social networks amplified by Dhanishta’s rhythmic, intellectual energy...'). Include sign, degrees, nakshatra/pada, house, retrograde status, house lordships, aspects (e.g., Sun’s 7th house aspect, Jupiter’s 5th/7th/9th aspects, Ketu’s 5th house aspect), conjunctions, nakshatra ruler’s placement, and Rahu-Ketu axis dynamics. Provide at least 50 words per planet.",
            "- **house_analysis**: Object with keys for houses 1-12 (e.g., 'house_10': 'Capricorn at [degree], lord Saturn at 27°0' in Leo, 5th house, retrograde, no planets, receives Saturn’s 10th aspect, indicates disciplined career path with potential delays...'). Include cusp sign/degrees, lord placement, planets in house, aspects received, and house strength. Provide at least 50 words per house.",
            "- **key_influences**: Object with keys for major life areas (e.g., 'career': 'Saturn at 27°0' in 5th house as 10th lord, retrograde, suggests disciplined but delayed career growth...', 'social_networks': 'Ketu at 2°36' in 11th house indicates spiritual connections...'). Cover career (10th house), relationships (2nd/5th/7th/11th houses), wealth (2nd house), spirituality (9th/12th houses).",
            "- **strengths_challenges**: Object with 'strengths' and 'challenges' arrays, each with bullet points tied to chart (e.g., 'Strength: Saturn at 27°0' as 10th lord promotes discipline', 'Challenge: Saturn’s retrograde status may delay career gains').",
            "",
            "Ensure every statement references specific chart details (e.g., degrees, nakshatras, padas, retrogrades, aspects, conjunctions, nakshatra rulers). Use exact degrees and padas to derive specific interpretations (e.g., Ketu at 2°36' in Dhanishta pada 3 indicates spiritual detachment amplified by rhythmic, intellectual energy of late Dhanishta). Avoid vague phrases (e.g., 'spiritual nature', 'career success'). Provide detailed interpretations to support precise answers for specific questions."
        ])
        
        return "\n".join(prompt_lines)
        
    except Exception as e:
        logger.error(f"Error building natal prompt: {str(e)}")
        raise ValueError(f"Failed to build natal prompt: {str(e)}")
def build_system_prompt() -> str:
    """Build the system prompt for chart interpretation."""
    return """You are Astro Ratan, a skilled Vedic astrologer with deep knowledge of planetary influences, 
    house meanings, and chart synthesis. You provide accurate, insightful interpretations that help 
    people understand their cosmic blueprint. Your responses are structured, clear, and actionable."""

def build_d9_prompt(chart_data: Dict[str, Any]) -> str:
    """
    Build a structured prompt for precomputing a D9 (Navamsa) chart interpretation, ensuring all planets and houses are included to avoid data loss.
    
    Args:
        chart_data: Dictionary containing D9 chart information
        
    Returns:
        Formatted prompt string for GPT-4o mini
    """
    try:
        # Extract chart components - matching actual d9.json structure
        planetary_positions_data = chart_data.get("planetary_positions", {})
        ascendant = chart_data.get("ascendant", {})
        notes = chart_data.get("notes", {})
        user_name = chart_data.get("user_name", "")
        
        # Validate all planets are present
        required_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
        missing_planets = [planet for planet in required_planets if planet not in planetary_positions_data]
        if missing_planets:
            logger.warning(f"Missing planets in D9 chart data: {missing_planets}. Adding placeholders to ensure completeness.")
            for planet in missing_planets:
                planetary_positions_data[planet] = {
                    "sign": "Unknown",
                    "degrees": "0°0'",
                    "house": "Unknown",
                    "retrograde": "",
                    "nakshatra": "",
                    "pada": ""
                }
        
        prompt_lines = [
            "You are an expert Vedic astrologer with deep knowledge of Navamsa (D9) chart interpretation, marriage compatibility, spiritual evolution, and dharmic purpose. Precompute a detailed D9 interpretation for a downstream assistant answering specific questions (e.g., marriage timing, spouse characteristics, spiritual path, relationship karma). Provide a precise, granular analysis, referencing exact details (degrees, nakshatras, padas, retrogrades, house positions, aspects, conjunctions, nakshatra rulers, planetary relationships in D9). Avoid generic statements—every insight must tie to specific D9 chart elements (e.g., 'Venus at 28°34' in Virgo Chitra pada 2, 4th house, suggests analytical partner with perfectionist tendencies in domestic harmony' instead of 'good marriage'). Ensure ALL planets (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) and ALL 12 houses are fully analyzed to prevent data loss.",
            "",
            "=== D9 CHART DETAILS ===",
            ""
        ]
        
        if user_name:
            prompt_lines.extend([f"D9 Chart for: {user_name}", ""])
        
        if notes:
            ayanamsa = notes.get("ayanamsa", "")
            chart_type = notes.get("chart_type", "")
            house_system = notes.get("house_system", "")
            ayanamsa_value = notes.get("ayanamsa_value", "")
            if ayanamsa or chart_type or house_system:
                prompt_lines.append("Chart Specifications:")
                if chart_type:
                    prompt_lines.append(f"- Chart Type: {chart_type}")
                if ayanamsa:
                    prompt_lines.append(f"- Ayanamsa: {ayanamsa}")
                if ayanamsa_value:
                    prompt_lines.append(f"- Ayanamsa Value: {ayanamsa_value}")
                if house_system:
                    prompt_lines.append(f"- House System: {house_system}")
                prompt_lines.append("")
        
        if ascendant:
            asc_sign = ascendant.get("sign", "Unknown")
            asc_degree_str = ascendant.get("degrees", "0.00°")
            asc_nakshatra = ascendant.get("nakshatra", "")
            asc_pada = ascendant.get("pada", "")
            prompt_lines.extend([
                "D9 Ascendant (Navamsa Lagna):",
                f"- Sign: {asc_sign}, Exact Degrees: {asc_degree_str} (1st House)",
                f"- Nakshatra: {asc_nakshatra} (Pada {asc_pada})" if asc_pada else f"- Nakshatra: {asc_nakshatra}",
                ""
            ])
        
        if planetary_positions_data:
            prompt_lines.append("Planetary Positions in D9:")
            for planet_name in required_planets:
                planet_data = planetary_positions_data.get(planet_name, {})
                sign = planet_data.get("sign", "Unknown")
                degree_str = planet_data.get("degrees", "0.00°")
                house = planet_data.get("house", "Unknown")
                retrograde_status = "Retrograde" if planet_data.get("retrograde", "").upper() == "R" else "Direct"
                nakshatra = planet_data.get("nakshatra", "")
                pada = planet_data.get("pada", "")
                house_str = f"{house}th" if isinstance(house, int) else house
                line = f"- {planet_name}: Sign: {sign}, Exact Degrees: {degree_str}, House: {house_str}, Status: {retrograde_status}"
                if nakshatra:
                    line += f", Nakshatra: {nakshatra} (Pada {pada})" if pada else f", Nakshatra: {nakshatra}"
                prompt_lines.append(line)
            prompt_lines.append("")
        
        prompt_lines.extend([
            "=== D9 INTERPRETATION INSTRUCTIONS ===",
            "",
            "Generate a complete D9 (Navamsa) interpretation in JSON format. Be brutally precise with chart specifics. CRITICAL: Stay within token limits while covering ALL 9 planets and key D9 elements. Structure:",
            "",
            "**planetary_analysis**: Object with each planet (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) containing exactly 30-35 words focused on D9 marriage/spiritual significance:",
            "- Include exact degrees, nakshatra/pada, house, retrograde status",
            "- Focus on spouse traits, marriage dynamics, spiritual evolution",
            "- Reference nakshatra ruler's D9 placement for deeper insights",
            "- Avoid generic phrases - tie everything to specific chart positions",
            "",
            "**key_influences**: Object with these 6 essential D9 areas (25-30 words each):",
            "- marriage_timing: When marriage likely occurs based on planetary positions",
            "- spouse_characteristics: Physical, mental, spiritual traits of partner", 
            "- relationship_dynamics: How partnership functions and evolves",
            "- spiritual_path: Dharmic lessons through marriage/relationships",
            "- domestic_harmony: Home life, family dynamics, emotional fulfillment",
            "- karmic_patterns: Past-life connections, relationship karma to resolve",
            "",
            "**strengths_challenges**: Object with 'strengths' (4 items) and 'challenges' (4 items) arrays - each bullet point 15-20 words, tied to specific planetary positions/aspects in D9.",
            "",
            "ABSOLUTE REQUIREMENTS:",
            "- Be brutally honest and precise",
            "- Every statement must reference exact degrees, nakshatras, houses, retrograde status",
            "- Use exact degrees and padas to derive specific interpretations (e.g., Venus at 28°24' in Vishakha pada 3 indicates partnership challenges in later degrees, requiring balance between desires and dharma)",
            "- No vague interpretations - everything tied to specific chart elements", 
            "- Focus purely on D9 themes: marriage, spouse, spirituality, dharma",
            "- Total response must not exceed 1200 words to prevent truncation",
            "- Ensure ALL 9 planets are covered in planetary_analysis section"
        ])
        
        return "\n".join(prompt_lines)
        
    except Exception as e:
        logger.error(f"Error building D9 prompt: {str(e)}")
        raise ValueError(f"Failed to build D9 prompt: {str(e)}")

def build_d10_prompt(chart_data: Dict[str, Any]) -> str:
    """
    Build a structured prompt for precomputing a D10 (Dasamsa) chart interpretation, ensuring all planets and houses are included to avoid data loss.
    
    Args:
        chart_data: Dictionary containing D10 chart information
        
    Returns:
        Formatted prompt string for GPT-4o mini
    """
    try:
        # Extract chart components - matching actual d10.json structure
        planetary_positions_data = chart_data.get("planetary_positions", {})
        ascendant = chart_data.get("ascendant", {})
        notes = chart_data.get("notes", {})
        user_name = chart_data.get("user_name", "")
        
        # Validate all planets are present
        required_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
        missing_planets = [planet for planet in required_planets if planet not in planetary_positions_data]
        if missing_planets:
            logger.warning(f"Missing planets in D10 chart data: {missing_planets}. Adding placeholders to ensure completeness.")
            for planet in missing_planets:
                planetary_positions_data[planet] = {
                    "sign": "Unknown",
                    "degrees": "0°0'",
                    "house": "Unknown",
                    "retrograde": "",
                    "nakshatra": "",
                    "pada": ""
                }
        
        prompt_lines = [
            "You are an expert Vedic astrologer with deep knowledge of Dasamsa (D10) chart interpretation, career analysis, professional dharma, and karmic work purpose. Precompute a detailed D10 interpretation for a downstream assistant answering specific questions (e.g., career path, business success, professional timing, authority potential). Provide a precise, granular analysis, referencing exact details (degrees, nakshatras, padas, retrogrades, house positions, aspects, conjunctions, nakshatra rulers, planetary relationships in D10). Avoid generic statements—every insight must tie to specific D10 chart elements (e.g., 'Sun at 21°48' in Virgo Hasta pada 4, 4th house, suggests detail-oriented leadership in home/real estate sectors' instead of 'good career'). Ensure ALL planets (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) and ALL 12 houses are fully analyzed to prevent data loss.",
            "",
            "=== D10 CHART DETAILS ===",
            ""
        ]
        
        if user_name:
            prompt_lines.extend([f"D10 Chart for: {user_name}", ""])
        
        if notes:
            ayanamsa = notes.get("ayanamsa", "")
            chart_type = notes.get("chart_type", "")
            house_system = notes.get("house_system", "")
            d1_ascendant_longitude = notes.get("d1_ascendant_longitude", "")
            if ayanamsa or chart_type or house_system:
                prompt_lines.append("Chart Specifications:")
                if chart_type:
                    prompt_lines.append(f"- Chart Type: {chart_type}")
                if ayanamsa:
                    prompt_lines.append(f"- Ayanamsa: {ayanamsa}")
                if d1_ascendant_longitude:
                    prompt_lines.append(f"- D1 Ascendant Longitude: {d1_ascendant_longitude}")
                if house_system:
                    prompt_lines.append(f"- House System: {house_system}")
                prompt_lines.append("")
        
        if ascendant:
            asc_sign = ascendant.get("sign", "Unknown")
            asc_degree_str = ascendant.get("degrees", "0.00°")
            asc_nakshatra = ascendant.get("nakshatra", "")
            asc_pada = ascendant.get("pada", "")
            prompt_lines.extend([
                "D10 Ascendant (Dasamsa Lagna):",
                f"- Sign: {asc_sign}, Exact Degrees: {asc_degree_str} (1st House)",
                f"- Nakshatra: {asc_nakshatra} (Pada {asc_pada})" if asc_pada else f"- Nakshatra: {asc_nakshatra}",
                ""
            ])
        
        if planetary_positions_data:
            prompt_lines.append("Planetary Positions in D10:")
            for planet_name in required_planets:
                planet_data = planetary_positions_data.get(planet_name, {})
                sign = planet_data.get("sign", "Unknown")
                degree_str = planet_data.get("degrees", "0.00°")
                house = planet_data.get("house", "Unknown")
                retrograde_status = "Retrograde" if planet_data.get("retrograde", "").upper() == "R" else "Direct"
                nakshatra = planet_data.get("nakshatra", "")
                pada = planet_data.get("pada", "")
                house_str = f"{house}th" if isinstance(house, int) else house
                line = f"- {planet_name}: Sign: {sign}, Exact Degrees: {degree_str}, House: {house_str}, Status: {retrograde_status}"
                if nakshatra:
                    line += f", Nakshatra: {nakshatra} (Pada {pada})" if pada else f", Nakshatra: {nakshatra}"
                prompt_lines.append(line)
            prompt_lines.append("")
        
        prompt_lines.extend([
            "=== D10 INTERPRETATION INSTRUCTIONS ===",
            "",
            "Generate a complete D10 (Dasamsa) interpretation in JSON format. Be brutally precise with chart specifics. CRITICAL: Stay within token limits while covering ALL 9 planets and key D10 elements. Structure:",
            "",
            "**planetary_analysis**: Object with each planet (Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu) containing exactly 30-35 words focused on D10 career/professional significance:",
            "- Include exact degrees, nakshatra/pada, house, retrograde status",
            "- Focus on career impact, professional skills, work environment preferences",
            "- Reference nakshatra ruler's D10 placement for deeper career insights",
            "- Avoid generic phrases - tie everything to specific chart positions",
            "",
            "**key_influences**: Object with these 6 essential D10 areas (25-30 words each):",
            "- career_path: Primary professional direction based on planetary strengths",
            "- success_timing: When career peaks, recognition, and achievements occur",
            "- business_acumen: Entrepreneurial abilities, trade success, commercial ventures", 
            "- authority_leadership: Management skills, government connections, power dynamics",
            "- work_environment: Office culture, team dynamics, workplace preferences",
            "- professional_dharma: Life's work purpose, societal contribution, karmic career",
            "",
            "**strengths_challenges**: Object with 'strengths' (4 items) and 'challenges' (4 items) arrays - each bullet point 15-20 words, tied to specific planetary positions/aspects in D10.",
            "",
            "ABSOLUTE REQUIREMENTS:",
            "- Be brutally honest and precise",
            "- Every statement must reference exact degrees, nakshatras, houses, retrograde status",
            "- Use exact degrees and padas to derive specific interpretations (e.g., Venus at 28°24' in Vishakha pada 3 indicates partnership challenges in later degrees, requiring balance between desires and dharma)",
            "- No vague interpretations - everything tied to specific chart elements",
            "- Focus purely on D10 themes: career, profession, authority, recognition, dharma",
            "- Total response must not exceed 1200 words to prevent truncation",
            "- Ensure ALL 9 planets are covered in planetary_analysis section"
        ])
        
        return "\n".join(prompt_lines)
        
    except Exception as e:
        logger.error(f"Error building D10 prompt: {str(e)}")
        raise ValueError(f"Failed to build D10 prompt: {str(e)}")

def build_moon_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for Moon chart - emotional and mental analysis."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # For Moon chart, Moon's position becomes the ascendant
        moon_position = planetary_positions.get("Moon", {})
        moon_sign = moon_position.get("sign", "Unknown")
        moon_degrees = moon_position.get("degrees", "Unknown")
        
        # Format planetary positions relative to Moon
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house} from Moon) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# MOON CHART INTERPRETATION - EMOTIONAL & MENTAL ANALYSIS

You are an expert Vedic astrologer analyzing a Moon chart (Chandra Lagna), where the Moon's position serves as the ascendant, revealing emotional patterns and mental framework.

## CHART DATA:
**Moon as Ascendant:** {moon_sign} at {moon_degrees}

**Planetary Positions (from Moon):**
{planets_formatted}

## INTERPRETATION FOCUS:
The Moon chart specifically reveals:
1. **Emotional Landscape**: Core emotional patterns, feeling responses, mood cycles
2. **Mental Framework**: Thought processes, psychological resilience, mental stability
3. **Maternal Influences**: Mother's impact, family emotional patterns, nurturing received
4. **Intuitive Capabilities**: Psychic sensitivity, inner knowing, emotional intelligence
5. **Subconscious Drives**: Deep motivations, unconscious patterns, instinctual responses
6. **Adaptability**: Flexibility, coping mechanisms, emotional adjustment abilities

## ANALYSIS REQUIREMENTS:
- Focus on Moon's sign and house position for core emotional nature
- Examine planets in 4th house from Moon for home and family emotional dynamics
- Analyze Mercury's position from Moon for mind-emotion integration
- Consider Venus from Moon for emotional pleasures and relationship patterns
- Evaluate Jupiter from Moon for emotional wisdom and spiritual feelings

## OUTPUT FORMAT:
**Emotional Landscape:** [Core feeling patterns, emotional responses, mood characteristics]
**Mental Framework:** [Thought processes, psychological makeup, mental stability factors]
**Maternal & Family Influences:** [Mother's impact, family emotional legacy, nurturing patterns]
**Intuitive Profile:** [Psychic abilities, inner sensitivity, emotional intelligence level]
**Subconscious Patterns:** [Deep drives, unconscious motivations, instinctual behaviors]
**Adaptability & Coping:** [Emotional flexibility, stress responses, adjustment mechanisms]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on emotional patterns, mental framework, and lunar influences as revealed by the Moon chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building Moon prompt: {str(e)}")
        raise ValueError(f"Failed to build Moon prompt: {str(e)}")

def build_bhava_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for Bhava chart - house-based analysis."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# BHAVA CHART INTERPRETATION - HOUSE-BASED LIFE ANALYSIS

You are an expert Vedic astrologer analyzing a Bhava chart (Equal House System), which reveals house-based planetary strengths and balanced life area analysis.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The Bhava chart specifically reveals:
1. **House Strength Analysis**: Equal 30-degree houses showing balanced life priorities
2. **Life Area Balance**: How energy is distributed across different life domains
3. **Planetary House Power**: Strength of planets in their house positions
4. **Life Theme Priorities**: Which life areas receive most cosmic emphasis
5. **House Lordship Effects**: How house rulers influence life experiences
6. **Aspect Patterns**: Inter-house planetary connections and influences

## ANALYSIS REQUIREMENTS:
- Analyze each house (1st-12th) for planetary occupancy and strength
- Examine house lords and their positions for life area development
- Consider planetary aspects between houses for integrated life themes
- Evaluate angular (1,4,7,10), succedent (2,5,8,11), and cadent (3,6,9,12) house emphasis
- Focus on life balance and areas of concentration vs. neglect

## OUTPUT FORMAT:
**House-by-House Analysis:** [Detailed analysis of each house's planetary influences and life themes]
**Life Priority Areas:** [Strongest houses indicating major life focus and energy concentration]
**Balance Assessment:** [How evenly distributed life energies are across different domains]
**House Lord Influences:** [Impact of ruling planets on their respective life areas]
**Integration Patterns:** [How different life areas connect and support each other]
**Overall Life Balance:** [Harmony between material, emotional, mental, and spiritual life areas]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on house-based life balance and area-wise planetary influences as revealed by the Bhava chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building Bhava prompt: {str(e)}")
        raise ValueError(f"Failed to build Bhava prompt: {str(e)}")

def build_dasha_prompt(dasha_data: Dict[str, Any]) -> str:
    """
    Build a structured prompt for Dasha periods interpretation with brutal precision and consistency.
    Uses hybrid-filtered dasha data with multi-level granularity for accurate timing predictions.
    """
    try:
        # Extract dasha information
        current_dasha = dasha_data.get("current_dasha", {})
        dasha_timeline = dasha_data.get("dasha_timeline", [])
        birth_info = dasha_data.get("birth_info", {})
        
        # Build comprehensive prompt with brutal precision
        prompt_lines = [
            "You are an expert Vedic astrologer with deep knowledge of Vimshottari Dasha system, planetary periods, timing predictions, and karmic life events. Precompute a detailed Dasha interpretation for a downstream assistant answering specific questions (e.g., career timing, marriage periods, health cycles, spiritual phases). Provide brutally precise analysis referencing exact dates, planetary combinations, period durations, and multi-level dasha hierarchies. Avoid generic statements—every insight must tie to specific dasha elements (e.g., 'Mercury-Saturn-Moon period from June 19, 2025 to September 9, 2025 with Saturn Sookshma July 24-August 6 indicates structured communication challenges in domestic matters' instead of 'communication issues'). Use the hybrid-filtered timeline data covering high-precision windows (±2 months Sookshma/Pran) and extended context (+12 months Pratyantardasha) for optimal timing accuracy.",
            "",
            "=== CURRENT DASHA PERIODS (ALL ACTIVE LEVELS) ===",
            ""
        ]
        
        # Add birth context
        if birth_info:
            user_name = birth_info.get("user_name", "")
            nakshatra = birth_info.get("nakshatra_at_birth", "")
            moon_longitude = birth_info.get("moon_longitude", "")
            
            if user_name:
                prompt_lines.append(f"Dasha Analysis for: {user_name}")
            if nakshatra:
                prompt_lines.append(f"Birth Nakshatra: {nakshatra} (Vimshottari Dasha starting point)")
            if moon_longitude:
                prompt_lines.append(f"Moon Longitude: {moon_longitude}")
            prompt_lines.append("")
        
        # Current active periods with full hierarchy
        mahadasha = current_dasha.get("mahadasha", {})
        antardasha = current_dasha.get("antardasha", {})
        pratyantardasha = current_dasha.get("pratyantardasha", {})
        sookshma_dasha = current_dasha.get("sookshma_dasha", {})
        pran_dasha = current_dasha.get("pran_dasha", {})
        
        if mahadasha.get('planet'):
            duration_years = mahadasha.get('duration_years', 0)
            prompt_lines.append(f"**MAHADASHA (Level 1)**: {mahadasha['planet']} - {mahadasha.get('start', 'Unknown')} to {mahadasha.get('end', 'Unknown')} ({duration_years} years total)")
        
        if antardasha.get('planet'):
            duration_years = antardasha.get('duration_years', 0)
            prompt_lines.append(f"**ANTARDASHA (Level 2)**: {antardasha['planet']} - {antardasha.get('start', 'Unknown')} to {antardasha.get('end', 'Unknown')} ({duration_years:.2f} years)")
        
        if pratyantardasha.get('planet'):
            duration_days = pratyantardasha.get('duration_days', 0)
            prompt_lines.append(f"**PRATYANTARDASHA (Level 3)**: {pratyantardasha['planet']} - {pratyantardasha.get('start', 'Unknown')} to {pratyantardasha.get('end', 'Unknown')} ({duration_days:.1f} days)")
        
        if sookshma_dasha.get('planet'):
            duration_days = sookshma_dasha.get('duration_days', 0)
            prompt_lines.append(f"**SOOKSHMA DASHA (Level 4)**: {sookshma_dasha['planet']} - {sookshma_dasha.get('start', 'Unknown')} to {sookshma_dasha.get('end', 'Unknown')} ({duration_days:.1f} days)")
        
        if pran_dasha.get('planet'):
            duration_hours = pran_dasha.get('duration_hours', 0)
            prompt_lines.append(f"**PRAN DASHA (Level 5)**: {pran_dasha['planet']} - {pran_dasha.get('start', 'Unknown')} to {pran_dasha.get('end', 'Unknown')} ({duration_hours:.1f} hours)")
        
        prompt_lines.append("")
        
        # Timeline analysis with hybrid filtering context
        if dasha_timeline:
            prompt_lines.extend([
                "=== HYBRID-FILTERED DASHA TIMELINE ===",
                "",
                "**High Precision Window (±2 months)**: Sookshma and Pran periods for immediate timing",
                "**Extended Context Window (+12 months)**: Pratyantardasha periods for medium-term planning",
                ""
            ])
            
            # Categorize timeline entries by level and time window
            high_precision_entries = []
            extended_context_entries = []
            
            for entry in dasha_timeline:
                level = entry.get('level', 0)
                if level >= 4:  # Sookshma (4) and Pran (5) - high precision
                    high_precision_entries.append(entry)
                elif level == 3:  # Pratyantardasha - extended context
                    extended_context_entries.append(entry)
            
            # High precision entries (Sookshma/Pran)
            if high_precision_entries:
                prompt_lines.append("**IMMEDIATE TIMING (High Precision - Sookshma/Pran Levels):**")
                for entry in high_precision_entries[:15]:  # Limit for readability
                    period = entry.get("period", "Period")
                    planet = entry.get("planet", "Unknown")
                    start = entry.get("start", "Unknown")
                    end = entry.get("end", "Unknown")
                    level = entry.get("level", 0)
                    
                    # Add parent planet context for deeper levels
                    parent_context = ""
                    if level >= 4:  # Sookshma or Pran
                        maha_planet = entry.get('mahadasha_planet', '')
                        antara_planet = entry.get('antardasha_planet', '')
                        pratya_planet = entry.get('pratyantardasha_planet', '')
                        if maha_planet and antara_planet and pratya_planet:
                            parent_context = f" (in {maha_planet}-{antara_planet}-{pratya_planet})"
                    
                    duration_info = ""
                    if entry.get('duration_days'):
                        duration_info = f" - {entry['duration_days']:.1f} days"
                    elif entry.get('duration_hours'):
                        duration_info = f" - {entry['duration_hours']:.1f} hours"
                    
                    prompt_lines.append(f"- {period} Level {level}: {planet}{parent_context} ({start} to {end}){duration_info}")
                
                prompt_lines.append("")
            
            # Extended context entries (Pratyantardasha)
            if extended_context_entries:
                prompt_lines.append("**MEDIUM-TERM PLANNING (Extended Context - Pratyantardasha Level):**")
                for entry in extended_context_entries:
                    period = entry.get("period", "Period")
                    planet = entry.get("planet", "Unknown")
                    start = entry.get("start", "Unknown")
                    end = entry.get("end", "Unknown")
                    duration_days = entry.get('duration_days', 0)
                    
                    maha_planet = entry.get('mahadasha_planet', '')
                    antara_planet = entry.get('antardasha_planet', '')
                    parent_context = f" (in {maha_planet}-{antara_planet})" if maha_planet and antara_planet else ""
                    
                    prompt_lines.append(f"- {period}: {planet}{parent_context} ({start} to {end}) - {duration_days:.1f} days")
                
                prompt_lines.append("")
        
        # Interpretation instructions with brutal precision requirements
        prompt_lines.extend([
            "=== DASHA INTERPRETATION INSTRUCTIONS ===",
            "",
            "Generate a comprehensive Dasha interpretation in structured format. Be brutally precise with timing and planetary combinations. CRITICAL: Reference exact dates, durations, and multi-level dasha hierarchies. Structure:",
            "",
            "**current_period_analysis**: Detailed analysis of active periods with exact timing:",
            "- Focus on current Mahadasha-Antardasha-Pratyantardasha combination effects",
            "- Include Sookshma and Pran influences for immediate timing (days/hours precision)",
            "- Reference exact start/end dates and duration for each active level",
            "- Analyze planetary combinations and their synergistic effects",
            "- Avoid generic phrases - tie everything to specific period combinations",
            "",
            "**timing_predictions**: Precise event timing based on dasha transitions:",
            "- Key dates from high-precision Sookshma/Pran changes",
            "- Medium-term opportunities from Pratyantardasha shifts", 
            "- Optimal timing windows for major decisions (career, marriage, investments)",
            "- Warning periods requiring caution and specific dates to avoid",
            "- Reference exact planetary period combinations for each prediction",
            "",
            "**life_events_forecast**: Expected developments tied to specific dasha periods:",
            "- Career opportunities and challenges with exact timing windows",
            "- Relationship developments, marriage timing, family events",
            "- Health cycles, spiritual phases, financial fluctuations",
            "- Educational pursuits, travel, property matters timing",
            "- Each prediction must reference specific dasha combination and dates",
            "",
            "**transition_analysis**: Impact of upcoming period changes:",
            "- Analysis of Sookshma/Pran transitions in next 2 months (high precision)",
            "- Pratyantardasha changes in next 12 months (extended context)",
            "- How planetary energy shifts affect different life areas",
            "- Preparation strategies for major dasha transitions",
            "- Specific dates when new influences begin",
            "",
            "**remedial_guidance**: Actionable recommendations with timing:",
            "- Best periods for starting new ventures with exact dates",
            "- Optimal timing for important decisions (marriage, career, investments)",
            "- Periods requiring caution and specific protective measures",
            "- Spiritual practices aligned with current planetary periods",
            "- Gemstone, mantra, or ritual recommendations tied to active dashas",
            "",
            "ABSOLUTE REQUIREMENTS:",
            "- Be brutally honest about challenging periods and exact timing",
            "- Every prediction must reference specific dasha combinations and exact dates",
            "- Use multi-level dasha hierarchy (Maha-Antara-Pratya-Sookshma-Pran) for precision",
            "- Reference duration information (years/days/hours) for impact intensity",
            "- No vague interpretations - everything tied to specific planetary periods",
            "- Focus on actionable timing insights for practical life decisions",
            "- Acknowledge hybrid filtering: high precision (±2 months) vs extended context (+12 months)",
            "- Total response optimized for token efficiency while maintaining precision"
        ])
        
        return "\n".join(prompt_lines)
        
    except Exception as e:
        logger.error(f"Error building Dasha prompt: {str(e)}")
        raise ValueError(f"Failed to build Dasha prompt: {str(e)}")

# Additional prompt builders for other divisional charts
def build_d2_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D2 (Hora) chart - wealth and fortune."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D2 (HORA) CHART INTERPRETATION - WEALTH & FORTUNE ANALYSIS

You are an expert Vedic astrologer analyzing a D2 (Hora) chart, the 2nd divisional chart that reveals wealth patterns, financial prosperity, and material success potential.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D2 chart specifically reveals:
1. **Wealth Accumulation**: Natural capacity for building and retaining wealth
2. **Income Sources**: Primary and secondary streams of financial gain
3. **Material Assets**: Property, investments, and tangible wealth patterns
4. **Financial Stability**: Long-term monetary security and prosperity cycles
5. **Business Acumen**: Commercial success and investment opportunities
6. **Spending Patterns**: Financial discipline and resource management

## ANALYSIS REQUIREMENTS:
- Focus on planetary positions in houses 2, 5, 9, 11 (wealth houses)
- Examine Jupiter, Venus, Mercury influences on financial matters
- Analyze ascendant lord's position for overall wealth potential
- Consider yogas and combinations for material prosperity
- Evaluate malefic influences that may obstruct wealth flow

## OUTPUT FORMAT:
**Financial Potential:** [Overall wealth accumulation capacity]
**Primary Income Sources:** [Main earning methods and career paths]
**Investment Insights:** [Best investment strategies and timing]
**Material Assets:** [Property and tangible wealth indicators]
**Financial Challenges:** [Potential obstacles and solutions]
**Prosperity Timeline:** [Key periods for wealth growth]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on wealth, fortune, and material prosperity as revealed by the D2 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D2 prompt: {str(e)}")
        raise ValueError(f"Failed to build D2 prompt: {str(e)}")

def build_d3_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D3 (Drekkana) chart - siblings and courage."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D3 (DREKKANA) CHART INTERPRETATION - SIBLINGS & COURAGE ANALYSIS

You are an expert Vedic astrologer analyzing a D3 (Drekkana) chart, the 3rd divisional chart that reveals sibling relationships, courage, and mental strength.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D3 chart specifically reveals:
1. **Sibling Relationships**: Dynamics with brothers and sisters, family bonds
2. **Courage & Bravery**: Mental fortitude, ability to face challenges
3. **Short Journeys**: Travel patterns, communication skills
4. **Initiative Taking**: Leadership qualities and pioneering spirit
5. **Mental Strength**: Psychological resilience and determination
6. **Support Systems**: Help from siblings and close networks

## ANALYSIS REQUIREMENTS:
- Focus on 3rd house and its lord for sibling matters
- Examine Mars influence for courage and energy
- Analyze Mercury for communication and short travels
- Consider malefic influences that may create sibling conflicts
- Evaluate benefic aspects that strengthen family bonds

## OUTPUT FORMAT:
**Sibling Dynamics:** [Relationship with brothers/sisters, family support]
**Courage Profile:** [Mental strength, bravery, challenge-facing ability]
**Communication Skills:** [Expression, networking, persuasion abilities]
**Travel Patterns:** [Short journey tendencies, movement preferences]
**Initiative Power:** [Leadership qualities, starting new ventures]
**Family Support:** [Help received from siblings and close relatives]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on siblings, courage, and mental strength as revealed by the D3 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D3 prompt: {str(e)}")
        raise ValueError(f"Failed to build D3 prompt: {str(e)}")

def build_d4_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D4 (Chaturthamsha) chart - property and assets."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D4 (CHATURTHAMSHA) CHART INTERPRETATION - PROPERTY & ASSETS ANALYSIS

You are an expert Vedic astrologer analyzing a D4 (Chaturthamsha) chart, the 4th divisional chart that reveals property ownership, assets, and material comforts.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D4 chart specifically reveals:
1. **Property Ownership**: Real estate, land, and immovable assets
2. **Material Comforts**: Luxury items, vehicles, household goods
3. **Home Environment**: Living conditions, domestic harmony
4. **Asset Accumulation**: Building and maintaining property portfolio
5. **Family Legacy**: Inherited property and ancestral wealth
6. **Stability Factors**: Security through material possessions

## ANALYSIS REQUIREMENTS:
- Focus on 4th house and its lord for property matters
- Examine Moon's influence on home and emotional security
- Analyze Mars for land and real estate transactions
- Consider Venus for luxury items and aesthetic assets
- Evaluate Saturn for long-term property stability

## OUTPUT FORMAT:
**Property Potential:** [Real estate ownership, land acquisition prospects]
**Asset Portfolio:** [Types of assets likely to be accumulated]
**Home Life:** [Living conditions, domestic environment quality]
**Material Comforts:** [Luxury items, vehicles, lifestyle elements]
**Investment Strategy:** [Best approaches for property investment]
**Legacy Wealth:** [Inherited assets and family property influences]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on property, assets, and material comforts as revealed by the D4 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D4 prompt: {str(e)}")
        raise ValueError(f"Failed to build D4 prompt: {str(e)}")

def build_d7_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D7 (Saptamsa) chart - children and creativity."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D7 (SAPTAMSA) CHART INTERPRETATION - CHILDREN & CREATIVITY ANALYSIS

You are an expert Vedic astrologer analyzing a D7 (Saptamsa) chart, the 7th divisional chart that reveals children, progeny, and creative potential.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D7 chart specifically reveals:
1. **Children & Progeny**: Potential for offspring, number, gender tendencies
2. **Fertility & Conception**: Reproductive health and timing for children
3. **Parenting Dynamics**: Relationship with children, parenting style
4. **Creative Expression**: Artistic abilities, intellectual creativity
5. **Legacy Creation**: What you create or produce in life
6. **Teaching & Mentoring**: Ability to guide and nurture others

## ANALYSIS REQUIREMENTS:
- Focus on 5th house and Jupiter for children and creativity
- Examine Venus for creative expression and fertility
- Analyze Moon for nurturing capabilities and emotional connection with children
- Consider Mars for energy in creative pursuits and male offspring
- Evaluate 9th house for higher creative wisdom and teaching abilities

## OUTPUT FORMAT:
**Children & Progeny:** [Potential for offspring, timing, characteristics]
**Fertility Patterns:** [Reproductive health, conception timing, factors affecting fertility]
**Parenting Style:** [Approach to raising children, relationship dynamics]
**Creative Expression:** [Artistic talents, intellectual creativity, innovative abilities]
**Legacy & Teaching:** [What you create/leave behind, mentoring capabilities]
**Timing Insights:** [Favorable periods for conception, creative projects]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on children, creativity, and generative potential as revealed by the D7 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D7 prompt: {str(e)}")
        raise ValueError(f"Failed to build D7 prompt: {str(e)}")

def build_d12_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D12 (Dwadashamsha) chart - parents and ancestry."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D12 (DWADASHAMSHA) CHART INTERPRETATION - PARENTS & ANCESTRY ANALYSIS

You are an expert Vedic astrologer analyzing a D12 (Dwadashamsha) chart, the 12th divisional chart that reveals parental relationships, ancestral karma, and family lineage.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D12 chart specifically reveals:
1. **Parental Relationships**: Dynamics with mother and father, support received
2. **Ancestral Karma**: Inherited patterns, family blessings and challenges
3. **Family Legacy**: Wealth, property, traditions passed down through generations
4. **Lineage Influence**: Impact of family history on personal destiny
5. **Karmic Debts**: Obligations to family line, ancestral healing needs
6. **Inherited Talents**: Gifts and abilities passed through bloodline

## ANALYSIS REQUIREMENTS:
- Focus on 4th house and Moon for mother's influence and maternal lineage
- Examine 9th house and Sun for father's influence and paternal lineage
- Analyze Jupiter for ancestral blessings and spiritual inheritance
- Consider Saturn for karmic debts and ancestral challenges
- Evaluate 2nd and 11th houses for family wealth and support systems

## OUTPUT FORMAT:
**Parental Relationships:** [Dynamics with mother and father, quality of relationships]
**Ancestral Karma:** [Inherited patterns, family blessings, karmic influences]
**Family Legacy:** [Wealth inheritance, property, family traditions and values]
**Lineage Patterns:** [Recurring family themes, strengths and challenges across generations]
**Karmic Responsibilities:** [Obligations to family line, healing opportunities]
**Inherited Gifts:** [Talents, abilities, and wisdom passed down through bloodline]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on parental influences, ancestral karma, and family legacy as revealed by the D12 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D12 prompt: {str(e)}")
        raise ValueError(f"Failed to build D12 prompt: {str(e)}")

def build_d27_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D27 (Bhamsha) chart - strength and weakness."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D27 (BHAMSHA) CHART INTERPRETATION - STRENGTHS & WEAKNESSES ANALYSIS

You are an expert Vedic astrologer analyzing a D27 (Bhamsha) chart, the 27th divisional chart that reveals personal strengths, weaknesses, and sources of empowerment.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D27 chart specifically reveals:
1. **Personal Strengths**: Core talents, natural abilities, innate powers
2. **Areas of Weakness**: Vulnerabilities, challenges, areas needing development
3. **Sources of Empowerment**: What energizes and strengthens you
4. **Resilience Factors**: Ability to overcome obstacles and bounce back
5. **Self-Development Path**: Areas for growth and personal evolution
6. **Inner Resources**: Hidden potentials and untapped capabilities

## ANALYSIS REQUIREMENTS:
- Focus on ascendant lord for core personality strengths and weaknesses
- Examine Mars for physical strength, courage, and competitive abilities
- Analyze Jupiter for wisdom, knowledge, and spiritual strength
- Consider Sun for leadership qualities and self-confidence
- Evaluate Moon for emotional resilience and adaptability

## OUTPUT FORMAT:
**Personal Strengths:** [Core talents, natural abilities, dominant positive traits]
**Areas for Growth:** [Weaknesses, vulnerabilities, development opportunities]
**Sources of Empowerment:** [What energizes you, sources of inner strength]
**Resilience Profile:** [Ability to handle challenges, recovery mechanisms]
**Development Strategy:** [Recommended areas for self-improvement and growth]
**Hidden Potentials:** [Untapped abilities, latent talents waiting to be developed]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on personal strengths, weaknesses, and empowerment sources as revealed by the D27 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D27 prompt: {str(e)}")
        raise ValueError(f"Failed to build D27 prompt: {str(e)}")

def build_d30_prompt(chart_data: Dict[str, Any]) -> str:
    """Build prompt for D30 (Trimsamsa) chart - misfortune and evil."""
    try:
        # Extract chart data
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        houses = chart_data.get("houses", {})
        
        # Format ascendant
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "Unknown")
        
        # Format planetary positions
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            house = data.get("house", "Unknown")
            degrees = data.get("degrees", "Unknown")
            planets_text.append(f"- {planet}: {sign} (House {house}) at {degrees}")
        
        planets_formatted = "\n".join(planets_text) if planets_text else "Planetary data not available"
        
        prompt = f"""# D30 (TRIMSAMSA) CHART INTERPRETATION - CHALLENGES & PROTECTION ANALYSIS

You are an expert Vedic astrologer analyzing a D30 (Trimsamsa) chart, the 30th divisional chart that reveals potential misfortunes, obstacles, and protective measures.

## CHART DATA:
**Ascendant:** {asc_sign} at {asc_degrees}

**Planetary Positions:**
{planets_formatted}

## INTERPRETATION FOCUS:
The D30 chart specifically reveals:
1. **Potential Challenges**: Sources of difficulty, obstacles, adversities
2. **Areas of Caution**: Life areas requiring vigilance and careful attention
3. **Hidden Adversaries**: Unseen obstacles, secret enemies, hidden challenges
4. **Protective Measures**: Remedial actions, safeguards, preventive strategies
5. **Timing of Difficulties**: Periods of increased vulnerability or challenge
6. **Overcoming Strategies**: Methods to transform challenges into growth

## ANALYSIS REQUIREMENTS:
- Focus on malefic planets (Saturn, Mars, Rahu, Ketu) for challenge indicators
- Examine 6th, 8th, 12th houses for obstacles and hidden difficulties
- Analyze benefic planets (Jupiter, Venus) for protective influences
- Consider ascendant lord's strength for overall resilience
- Evaluate planetary debilitation and combustion for weakness areas

## OUTPUT FORMAT:
**Potential Challenges:** [Sources of difficulty, major obstacle areas, life vulnerabilities]
**Areas of Caution:** [Life domains requiring careful attention, timing considerations]
**Hidden Influences:** [Unseen obstacles, subconscious patterns, indirect challenges]
**Protective Measures:** [Recommended safeguards, remedial actions, strengthening practices]
**Timing Awareness:** [Periods of vulnerability, challenging phases to navigate carefully]
**Transformation Strategies:** [Methods to convert challenges into growth opportunities]

Provide a comprehensive yet concise analysis (400-600 words) focusing specifically on potential challenges, protective measures, and obstacle navigation as revealed by the D30 chart."""
        
        return prompt
        
    except Exception as e:
        logger.error(f"Error building D30 prompt: {str(e)}")
        raise ValueError(f"Failed to build D30 prompt: {str(e)}")

def build_astakavarga_prompt(chart_data: Dict[str, Any]) -> str:
    """Build optimized prompt for Astakavarga analysis with precise token efficiency."""
    try:
        # Extract and validate chart data structure
        ascendant = chart_data.get("ascendant", {})
        planetary_positions = chart_data.get("planetary_positions", {})
        sarvashtakavarga = chart_data.get("sarvashtakavarga", {})
        bhinnashtakavarga = chart_data.get("bhinnashtakavarga", {})
        user_name = chart_data.get("user_name", "")
        
        # Format ascendant efficiently 
        asc_sign = ascendant.get("sign", "Unknown")
        asc_degrees = ascendant.get("degrees", "0°0'")
        
        # Build planetary positions with exact degrees
        planets_text = []
        for planet, data in planetary_positions.items():
            sign = data.get("sign", "Unknown")
            degrees = data.get("degrees", "0°0'")
            planets_text.append(f"{planet}: {degrees} {sign}")
        planets_formatted = " | ".join(planets_text) if planets_text else "No data"
        
        # Format Sarvashtakavarga house scores efficiently
        house_scores = sarvashtakavarga.get("houses", {})
        sign_scores = sarvashtakavarga.get("signs", {})
        
        # Build house-wise bindus (most critical data)
        house_text = []
        for house, score in house_scores.items():
            house_num = house.replace("House ", "")
            house_text.append(f"H{house_num}:{score}")
        house_scores_text = " | ".join(house_text) if house_text else "No house data"
        
        # Build sign-wise bindus for timing
        sign_text = []
        for sign, score in sign_scores.items():
            sign_text.append(f"{sign}:{score}")
        sign_scores_text = " | ".join(sign_text) if sign_text else "No sign data"
        
        # Extract key individual planet contributions (most impactful only)
        bhinnas_text = []
        if bhinnashtakavarga:
            for planet, scores in bhinnashtakavarga.items():
                # Find highest and lowest scores for each planet
                max_score = max(scores.values()) if scores else 0
                min_score = min(scores.values()) if scores else 0
                max_sign = [k for k, v in scores.items() if v == max_score][0] if scores else "Unknown"
                min_sign = [k for k, v in scores.items() if v == min_score][0] if scores else "Unknown"
                bhinnas_text.append(f"{planet}:Max-{max_sign}({max_score}),Min-{min_sign}({min_score})")
        bhinnas_formatted = " | ".join(bhinnas_text) if bhinnas_text else "No bhinna data"
        
        prompt_lines = [
            "You are an expert Vedic astrologer specializing in Astakavarga analysis. Generate a structured JSON interpretation focusing on quantitative planetary strengths and precise timing predictions for a downstream assistant. Reference exact bindus, degrees, and specific periods. Avoid generic statements.",
            "",
            "=== ASTAKAVARGA DATA ===",
            f"User: {user_name}" if user_name else "",
            f"Ascendant: {asc_degrees} {asc_sign}",
            f"Planets: {planets_formatted}",
            f"House Bindus: {house_scores_text}",
            f"Sign Bindus: {sign_scores_text}", 
            f"Individual Peaks/Lows: {bhinnas_formatted}",
            "",
            "=== INTERPRETATION INSTRUCTIONS ===",
            "",
            "Generate a precise Astakavarga interpretation in JSON format. Be brutally specific with bindus counts and timing. Structure:",
            "",
            "**strength_analysis**: Object with each life area (career, wealth, relationships, health, spirituality, family) containing exactly 25-30 words focused on bindus scores:",
            "- Reference exact house bindus and sign scores for that area",
            "- Include planetary contributions from bhinnashtakavarga peaks/lows",
            "- Tie predictions to specific score ranges (35+=Excellent, 28-34=Good, 20-27=Average, <20=Challenging)",
            "- Avoid generic phrases - use exact bindus for precision",
            "",
            "**timing_predictions**: Object with these 4 essential periods (20-25 words each):",
            "  • 'current_3_months': Immediate timing based on current transit activations",
            "  • 'next_6_months': Short-term patterns using sign bindus",
            "  • 'yearly_forecast': Medium-term using planetary period bindus", 
            "  • 'peak_periods': Best timing windows based on highest bindus",
            "",
            "**quantitative_insights**: Object with precise numerical analysis:",
            "  • 'strongest_areas': Top 3 houses/signs with highest bindus (exact scores)",
            "  • 'development_areas': Bottom 3 houses/signs needing attention (exact scores)",
            "  • 'planetary_peaks': Individual planets with strongest sign placements",
            "  • 'remedial_priorities': Specific planets/areas with lowest bindus requiring remedies",
            "",
            "**success_probabilities**: Object rating likelihood of success in different areas:",
            "  • Use bindus scores to provide percentage-based success probabilities",
            "  • Include specific conditions that increase/decrease success rates",
            "  • Reference optimal timing windows for maximum success potential",
            "",
            "Focus ONLY on what the exact bindus reveal. Use scores 35+=Excellent potential, 28-34=Good opportunities, 20-27=Moderate effort needed, <20=Significant challenges/remedies required. Every prediction must cite specific bindus counts and planetary contributions."
        ]
        
        return "\n".join(prompt_lines)
        
    except Exception as e:
        logger.error(f"Error building Astakavarga prompt: {str(e)}")
        raise ValueError(f"Failed to build Astakavarga prompt: {str(e)}")

def build_transit_prompt(chart_data: Dict[str, Any]) -> str:
    """
    Build a structured prompt for precomputing transit interpretation, ensuring all current planetary positions are included to avoid data loss.
    
    Args:
        chart_data: Dictionary containing transit chart information with transit_positions and natal_ascendant
        
    Returns:
        Formatted prompt string for GPT-4o-mini
    """
    try:
        # Extract chart components - matching actual data structure
        transit_positions_data = chart_data.get("transit_positions", {})
        natal_ascendant = chart_data.get("natal_ascendant", {})
        birth_details = chart_data.get("birth_details", {})
        notes = chart_data.get("notes", {})
        user_name = chart_data.get("user_name", "")
        transit_time = chart_data.get("transit_time", "")
        
        # Validate all planets are present
        required_planets = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
        missing_planets = [planet for planet in required_planets if planet not in transit_positions_data]
        if missing_planets:
            logger.warning(f"Missing planets in transit data: {missing_planets}. Adding placeholders to ensure completeness.")
            for planet in missing_planets:
                transit_positions_data[planet] = {
                    "sign": "Unknown",
                    "degrees": "0°0'",
                    "house": "Unknown",
                    "retrograde": "",
                    "nakshatra": "",
                    "pada": ""
                }
        
        prompt_lines = [
            "You are an expert Vedic astrologer with deep knowledge of planetary transits, timing, aspects, and their effects on natal charts. Precompute a detailed transit interpretation for a downstream assistant answering specific timing questions (e.g., career opportunities, relationship timing, health periods, financial gains). Provide a precise, granular analysis, referencing exact details (current degrees, nakshatras, padas, retrograde status, house positions from natal ascendant, timing patterns). Avoid generic statements—every insight must tie to specific transit elements (e.g., 'Saturn at 7°37' in Pisces, 12th house from Aries ascendant, retrograde in Uttara Bhadrapada pada 2, suggests spiritual transformation through surrender' instead of 'spiritual growth'). Ensure ALL transiting planets are fully analyzed to prevent data loss.",
            "",
            "=== TRANSIT CHART DETAILS ===",
            ""
        ]
        
        if user_name:
            prompt_lines.extend([f"Transit Analysis for: {user_name}", ""])
        
        if transit_time:
            prompt_lines.extend([f"Transit Time: {transit_time}", ""])
        
        # Add analysis generation timestamp for transit freshness tracking
        from datetime import datetime
        prompt_lines.extend([f"Analysis Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}", ""])
        
        if notes:
            ayanamsa = notes.get("ayanamsa", "")
            chart_type = notes.get("chart_type", "")
            house_system = notes.get("house_system", "")
            if ayanamsa or chart_type or house_system:
                prompt_lines.append("Chart Specifications:")
                if chart_type:
                    prompt_lines.append(f"- Chart Type: {chart_type}")
                if ayanamsa:
                    prompt_lines.append(f"- Ayanamsa: {ayanamsa}")
                if house_system:
                    prompt_lines.append(f"- House System: {house_system}")
                prompt_lines.append("")
        
        if natal_ascendant:
            natal_sign = natal_ascendant.get("sign", "Unknown")
            natal_degree_str = natal_ascendant.get("degrees", "0°0'")
            natal_nakshatra = natal_ascendant.get("nakshatra", "")
            natal_pada = natal_ascendant.get("pada", "")
            prompt_lines.extend([
                "Natal Ascendant Reference:",
                f"- Sign: {natal_sign}, Exact Degrees: {natal_degree_str}",
                f"- Nakshatra: {natal_nakshatra} (Pada {natal_pada})" if natal_pada else f"- Nakshatra: {natal_nakshatra}",
                ""
            ])
        
        if transit_positions_data:
            prompt_lines.append("Current Transit Positions:")
            for planet_name in required_planets:
                planet_data = transit_positions_data.get(planet_name, {})
                sign = planet_data.get("sign", "Unknown")
                degree_str = planet_data.get("degrees", "0°0'")
                house = planet_data.get("house", "Unknown")
                retrograde_status = "Retrograde" if planet_data.get("retrograde", "").upper() == "R" else "Direct"
                nakshatra = planet_data.get("nakshatra", "")
                pada = planet_data.get("pada", "")
                house_str = f"{house}th" if isinstance(house, int) else house
                line = f"- {planet_name}: Sign: {sign}, Exact Degrees: {degree_str}, House: {house_str} (from natal ascendant), Status: {retrograde_status}"
                if nakshatra:
                    line += f", Nakshatra: {nakshatra} (Pada {pada})" if pada else f", Nakshatra: {nakshatra}"
                prompt_lines.append(line)
            prompt_lines.append("")
        
        prompt_lines.extend([
            "=== INTERPRETATION INSTRUCTIONS ===",
            "",
            "Provide a precomputed transit interpretation in JSON format to serve as context for a downstream assistant answering specific timing questions (e.g., career opportunities, relationship timing, health periods, financial gains). Use the same high-quality structure as natal analysis but focused on transit dynamics. Ensure ALL transiting planets are fully analyzed to prevent data loss. Include these sections:",
            "",
            "- **transit_analysis**: Object with keys for each transiting planet using 'details' format (e.g., 'Saturn': 'Saturn at 7°37' in Pisces, Uttara Bhadrapada pada 2, 12th house from Aries ascendant, retrograde. This placement indicates a period of spiritual surrender and dissolution of ego attachments. The 12th house transit suggests working through subconscious patterns and releasing old karmic debts. Uttara Bhadrapada's influence emphasizes wisdom gained through sacrifice and service. The retrograde motion intensifies inner reflection and past-life karma resolution, timing peaks August-October 2025...'). Include current sign, exact degrees, nakshatra/pada, house position from natal ascendant, retrograde status, timing implications, spiritual and practical effects. Provide at least 60 words per planet. Focus on natural flowing analysis like natal format.",
            "",
            "- **timing_patterns**: Object with keys for timing periods covering COMPLETE timing analysis:",
            "  • 'immediate_current': Current phase effects (next 2-4 weeks)",
            "  • 'upcoming_3_months': Short-term patterns (1-3 months ahead)", 
            "  • 'medium_term_6_months': Medium-term influences (3-6 months)",
            "  • 'long_term_12_months': Extended patterns (6-12 months)",
            "Example: 'immediate_current': 'Mercury retrograde at 20°15' in Cancer 4th house until August 15 activates home and family matters, requiring careful communication with relatives. Mars at 26°50' in Leo 5th house through September enhances creative projects but may cause conflicts in romantic relationships...'",
            "",
            "- **life_area_impacts**: Object with keys for ALL major life areas with detailed transit effects:",
            "  • 'career': Professional life, job opportunities, work environment changes",
            "  • 'relationships': Romantic partnerships, marriage timing, relationship dynamics", 
            "  • 'health': Physical well-being, medical concerns, energy levels",
            "  • 'finances': Money flow, investments, financial decisions, income changes",
            "  • 'spirituality': Inner growth, meditation, dharmic path, spiritual practices",
            "  • 'family': Home life, family relationships, domestic matters",
            "  • 'travel': Movement patterns, relocation, journeys",
            "  • 'education': Learning opportunities, skill development, teaching",
            "Example: 'career': 'Saturn retrograde in 12th house suggests behind-the-scenes work and spiritual approach to professional life. Jupiter in 3rd house enhances communication skills and learning opportunities affecting career growth...'",
            "",
            "- **favorable_caution_periods**: Object with 'favorable' and 'caution' arrays providing SPECIFIC date ranges:",
            "  • 'favorable': Array of optimal timing windows with exact dates and astrological reasons",
            "  • 'caution': Array of challenging periods with exact dates and areas to avoid",
            "Include at least 6-8 periods total covering next 12 months. Example: 'Favorable: August 15-30, 2025 - Venus in own sign Taurus 2nd house, Jupiter direct motion, optimal for financial decisions and relationship commitments', 'Caution: September 10-25, 2025 - Mars conjunct Ketu in Leo 5th house, Mercury retrograde shadow, avoid speculative investments and romantic commitments'",
            "",
            "- **planetary_combinations**: Object analyzing significant transit interactions (e.g., 'mars_ketu_conjunction': 'Mars conjunct Ketu at 25°-26° Leo in 5th house creates intense creative energy but potential for impulsive romantic decisions. Peak influence September 5-15, 2025...')",
            "",
            "Match the natal analysis quality - use natural flowing astrological language, specific degrees and timings, meaningful nakshatra interpretations, and practical life applications. Use exact degrees and padas to derive specific interpretations (e.g., Saturn at 7°37' in Uttara Bhadrapada pada 2 indicates wisdom gained through spiritual surrender in late degrees). Focus on timing, movement, and dynamic changes rather than static personality traits. Provide comprehensive context for answering ANY timing-related question."
        ])
        
        return "\n".join(prompt_lines)
        
    except Exception as e:
        logger.error(f"Error building transit prompt: {str(e)}")
        raise ValueError(f"Failed to build transit prompt: {str(e)}")
