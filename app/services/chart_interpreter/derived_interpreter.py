# class DerivedChartsInterpreter:
#     def __init__(self, derived_charts: dict):
#         """
#         Initialize the interpreter with derived charts data.
#         :param derived_charts: dict containing all derived chart types
#         """
#         self.derived_charts = derived_charts
#         self.supported_charts = ['MOON', 'BHAVA', 'D-9', 'D-10']

#     def assert_valid(self):
#         """
#         Validate the derived charts data structure.
#         """
#         if not isinstance(self.derived_charts, dict):
#             raise ValueError("derived_charts must be a dictionary")
        
#         # Check if at least one supported chart exists
#         available_charts = [chart for chart in self.supported_charts if chart in self.derived_charts]
#         if not available_charts:
#             raise ValueError(f"No supported derived charts found. Available: {list(self.derived_charts.keys())}")

#     def normalize_planetary_positions(self, chart_data: dict, chart_type: str) -> dict:
#         """
#         Normalize planetary positions to consistent format across all chart types.
#         :param chart_data: Raw chart data
#         :param chart_type: Type of chart (MOON, BHAVA, D-9, D-10)
#         :return: Normalized planetary positions as dict
#         """
#         if chart_type == 'MOON':
#             # Convert array format to dict format
#             positions_array = chart_data.get('planetary_positions', [])
#             normalized = {}
#             for planet_data in positions_array:
#                 planet_name = planet_data.get('planet', '')
#                 if planet_name:
#                     normalized[planet_name] = {
#                         'sign': planet_data.get('sign', ''),
#                         'house': planet_data.get('house', ''),
#                         'degrees': f"{planet_data.get('longitude', '0')}°",
#                         'nakshatra': planet_data.get('nakshatra', ''),
#                         'pada': planet_data.get('pada', ''),
#                         'retrograde': 'R' if planet_data.get('retrograde', False) else ''
#                     }
#             return normalized
            
#         elif chart_type == 'BHAVA':
#             # Map 'planets' to 'planetary_positions' format
#             planets = chart_data.get('planets', {})
#             normalized = {}
#             for planet, data in planets.items():
#                 normalized[planet] = {
#                     'sign': data.get('sign', ''),
#                     'house': data.get('house', ''),
#                     'degrees': f"{data.get('degrees', 0)}°",
#                     'nakshatra': data.get('nakshatra', ''),
#                     'pada': data.get('pada', ''),
#                     'retrograde': data.get('retrograde', '')
#                 }
#             return normalized
            
#         elif chart_type in ['D-9', 'D-10']:
#             # Already in correct format
#             positions = chart_data.get('planetary_positions', {})
#             normalized = {}
#             for planet, data in positions.items():
#                 normalized[planet] = {
#                     'sign': data.get('sign', ''),
#                     'house': data.get('house', ''),
#                     'degrees': data.get('degrees', ''),
#                     'nakshatra': data.get('nakshatra', ''),
#                     'pada': data.get('pada', ''),
#                     'retrograde': data.get('retrograde', '')
#                 }
#             return normalized
        
#         return {}

#     def extract_chart_metadata(self, chart_data: dict, chart_type: str) -> dict:
#         """
#         Extract metadata from each chart type.
#         """
#         if chart_type == 'MOON':
#             metadata = chart_data.get('metadata', {})
#             return {
#                 'chart_type': 'Moon Chart (Chandra Lagna)',
#                 'ayanamsa': metadata.get('ayanamsa', ''),
#                 'house_system': metadata.get('house_system', ''),
#                 'calculation_time': metadata.get('calculation_time', '')
#             }
#         elif chart_type == 'BHAVA':
#             return {
#                 'chart_type': 'Bhava Chart',
#                 'ayanamsa': 'Lahiri',  # Default assumption
#                 'house_system': 'Whole Sign'
#             }
#         elif chart_type in ['D-9', 'D-10']:
#             notes = chart_data.get('notes', {})
#             return {
#                 'chart_type': notes.get('chart_type', chart_type),
#                 'ayanamsa': notes.get('ayanamsa', ''),
#                 'house_system': notes.get('house_system', '')
#             }
#         return {}

#     def interpret_chart(self, chart_type: str) -> dict:
#         """
#         Interpret a specific derived chart.
#         """
#         if chart_type not in self.derived_charts:
#             return {'error': f'{chart_type} chart not available'}

#         chart_data = self.derived_charts[chart_type]
        
#         # Normalize planetary positions
#         normalized_positions = self.normalize_planetary_positions(chart_data, chart_type)
        
#         # Extract metadata
#         metadata = self.extract_chart_metadata(chart_data, chart_type)
        
#         # Analyze planetary positions
#         planetary_analysis = {}
#         for planet, data in normalized_positions.items():
#             sign = data.get('sign', '')
#             house = data.get('house', '')
#             degrees = data.get('degrees', '')
#             nakshatra = data.get('nakshatra', '')
#             pada = data.get('pada', '')
#             retrograde = data.get('retrograde', '')
#             retro_str = 'Retrograde' if retrograde else 'Direct'
            
#             planetary_analysis[planet] = f"{planet}: {sign}, House {house}, {degrees}, Nakshatra: {nakshatra} (Pada {pada}), {retro_str}"
        
#         # Extract ascendant info if available
#         ascendant_info = self.extract_ascendant_info(chart_data, chart_type)
        
#         return {
#             'metadata': metadata,
#             'ascendant': ascendant_info,
#             'planetary_positions': planetary_analysis,
#             'chart_significance': self.get_chart_significance(chart_type)
#         }

#     def extract_ascendant_info(self, chart_data: dict, chart_type: str) -> str:
#         """
#         Extract ascendant information for each chart type.
#         """
#         if chart_type == 'MOON':
#             chandra_lagna = chart_data.get('chandra_lagna', {})
#             sign = chandra_lagna.get('sign', '')
#             degree = chandra_lagna.get('degree', '')
#             nakshatra = chandra_lagna.get('nakshatra', '')
#             pada = chandra_lagna.get('pada', '')
#             return f"Chandra Lagna: {sign}, {degree}, Nakshatra: {nakshatra} (Pada {pada})"
        
#         elif chart_type in ['BHAVA', 'D-9', 'D-10']:
#             ascendant = chart_data.get('ascendant', {})
#             sign = ascendant.get('sign', '')
#             degrees = ascendant.get('degrees', '')
#             nakshatra = ascendant.get('nakshatra', '')
#             pada = ascendant.get('pada', '')
#             return f"Ascendant: {sign}, {degrees}, Nakshatra: {nakshatra} (Pada {pada})"
        
#         return "Ascendant information not available"

#     def get_chart_significance(self, chart_type: str) -> str:
#         """
#         Return the astrological significance of each chart type.
#         """
#         significance = {
#             'MOON': 'Moon chart shows emotional nature, mind, and how you perceive the world',
#             'BHAVA': 'Bhava chart shows house strength and planetary influences on life areas',
#             'D-9': 'Navamsa chart reveals marriage, relationships, and spiritual development',
#             'D-10': 'Dashamsha chart indicates career, profession, and public reputation'
#         }
#         return significance.get(chart_type, 'General divisional chart for specific life aspects')

#     def interpret(self) -> dict:
#         """
#         Interpret all available derived charts.
#         """
#         self.assert_valid()
        
#         results = {}
#         for chart_type in self.supported_charts:
#             if chart_type in self.derived_charts:
#                 results[chart_type] = self.interpret_chart(chart_type)
        
#         # Add summary
#         available_charts = list(results.keys())
#         results['summary'] = {
#             'available_charts': available_charts,
#             'total_charts': len(available_charts),
#             'interpretation_status': 'completed'
#         }
        
#         return results
import pytest
from app.services.session.bootstrap import initialize_session
from app.services.supabase.derived import DerivedChartDB

@pytest.mark.asyncio
async def test_derived_charts_debug():
    user_id = "9e1def97-d14a-4cc0-9f3d-61aa2492bbe9"
    
    # Check what charts are expected
    print(f"FIXED_CHART_CODES: {DerivedChartDB.FIXED_CHART_CODES}")
    print(f"Total expected charts: {len(DerivedChartDB.FIXED_CHART_CODES)}")
    
    result = await initialize_session(user_id)
    
    derived_data = result.get("derived_interpreted", {})
    
    # Check what we actually got
    print(f"\nActual charts in result: {list(derived_data.keys())}")
    print(f"Total charts returned: {len([k for k in derived_data.keys() if k != 'summary'])}")
    
    # Check if this is raw or interpreted data
    if 'MOON' in derived_data:
        moon_data = derived_data['MOON']
        print(f"\nMOON chart structure: {list(moon_data.keys())}")
        print(f"Is this interpreted? {'chart_significance' in moon_data or 'metadata' in moon_data}")
    
    # List missing charts
    missing = [code for code in DerivedChartDB.FIXED_CHART_CODES if code not in derived_data]
    print(f"\nMissing charts: {missing}")
