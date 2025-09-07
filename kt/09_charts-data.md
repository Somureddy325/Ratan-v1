# Charts Data Directory Documentation

## Overview

The `charts_data/` directory contains sample astrological chart data files in JSON format. These files serve as reference data, test fixtures, and examples of the chart data structure used throughout the application.

## Directory Structure

```
charts_data/
├── astakavarga.json      # Ashtakavarga chart data
├── d9.json               # Navamsa (D9) chart data  
├── d10.json              # Dasamsa (D10) chart data
└── dasha.json            # Dasha periods data
```

## File Specifications

### 1. Chart Data Format Standards

#### Common Structure
All chart files follow a standardized JSON structure:
```json
{
    "ascendant": {
        "degrees": "degrees format",
        "sign": "zodiac sign",
        "nakshatra": "constellation name",
        "pada": "pada number"
    },
    "notes": {
        "ayanamsa": "calculation system",
        "chart_type": "chart designation", 
        "house_system": "house calculation method"
    },
    "planetary_positions": {
        "planet_name": {
            "degrees": "precise position",
            "house": "house number",
            "sign": "zodiac sign",
            "nakshatra": "constellation",
            "pada": "pada number",
            "retrograde": "retrograde status"
        }
    }
}
```

#### Coordinate System
- **Degrees Format**: `"8° 20' 17\""` (degrees, minutes, seconds)
- **Sign System**: 12 zodiac signs (Aries through Pisces)
- **House System**: Whole Sign Houses (1-12)
- **Ayanamsa**: Lahiri system for sidereal calculations

### 2. File-Specific Details

#### astakavarga.json
**Purpose**: Ashtakavarga scoring system data
**Contains**:
- Ascendant position and degree
- Bhinnashtakavarga scores for each planet
- Point distribution across 12 zodiac signs
- Numerical scoring matrix for predictive analysis

**Data Structure**:
```json
{
    "ascendant": {
        "degrees": "8° 20' 17\"",
        "sign": "Aries"
    },
    "bhinnashtakavarga": {
        "Jupiter": {
            "Aquarius": 7, "Aries": 4, "Cancer": 4,
            // ... scores for all 12 signs
        },
        "Mars": {
            "Aquarius": 5, "Aries": 3, "Cancer": 1,
            // ... scores for all 12 signs  
        }
        // ... for all planets
    }
}
```

**Usage Context**:
- Strength analysis of planetary positions
- Predictive scoring calculations
- Compatibility and timing assessments
- Reference data for Ashtakavarga interpreters

#### d9.json (Navamsa Chart)
**Purpose**: Navamsa (9th divisional chart) data
**Contains**:
- Ascendant in Navamsa
- Planetary positions in D9 chart
- Nakshatra and pada information
- House placements in divisional chart

**Key Features**:
```json
{
    "ascendant": {
        "degrees": "15° 2' 41.98\"",
        "nakshatra": "Ardra",
        "pada": 3,
        "sign": "Gemini"
    },
    "planetary_positions": {
        "Jupiter": {
            "degrees": "0° 15' 7.76\"",
            "house": 1,
            "nakshatra": "Mrigashira",
            "pada": 3,
            "retrograde": "",
            "sign": "Gemini"
        }
        // ... all planetary positions
    }
}
```

**Usage Context**:
- Marriage and relationship analysis
- Spiritual development assessment
- Inner nature and character traits
- D9 chart interpretation algorithms

#### d10.json (Dasamsa Chart)
**Purpose**: Dasamsa (10th divisional chart) for career analysis
**Contains**:
- Career-focused planetary positions
- Professional indicators
- 10th house derivative analysis
- Work and reputation factors

**Usage Context**:
- Career guidance and predictions
- Professional achievement analysis
- Work environment compatibility
- Business and entrepreneurship assessment

#### dasha.json
**Purpose**: Planetary period (Dasha) system data
**Contains**:
- Mahadasha periods
- Antardasha sub-periods
- Timing calculations
- Current and upcoming periods

**Data Structure**:
```json
{
    "current_dasha": {
        "mahadasha": "planet_name",
        "antardasha": "sub_planet_name", 
        "start_date": "YYYY-MM-DD",
        "end_date": "YYYY-MM-DD"
    },
    "dasha_sequence": [
        {
            "planet": "planet_name",
            "duration_years": number,
            "start_date": "YYYY-MM-DD",
            "end_date": "YYYY-MM-DD"
        }
    ]
}
```

**Usage Context**:
- Timing predictions and life events
- Period-based analysis
- Favorable/unfavorable time identification
- Life cycle and transition planning

## Technical Implementation

### 1. Data Loading and Parsing

#### File Access Pattern
```python
import json
from pathlib import Path

class ChartDataLoader:
    def __init__(self):
        self.data_dir = Path("charts_data")
    
    async def load_chart_data(self, chart_type: str) -> dict:
        """Load chart data from JSON files"""
        file_path = self.data_dir / f"{chart_type}.json"
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    async def load_sample_charts(self) -> dict:
        """Load all sample chart types"""
        chart_types = ["d9", "d10", "astakavarga", "dasha"]
        charts = {}
        for chart_type in chart_types:
            charts[chart_type] = await self.load_chart_data(chart_type)
        return charts
```

#### Validation Schema
```python
from pydantic import BaseModel, Field
from typing import Dict, Optional

class PlanetaryPosition(BaseModel):
    degrees: str
    house: int = Field(ge=1, le=12)
    sign: str
    nakshatra: str
    pada: int = Field(ge=1, le=4)
    retrograde: Optional[str] = ""

class ChartData(BaseModel):
    ascendant: Dict[str, str]
    notes: Dict[str, str]
    planetary_positions: Dict[str, PlanetaryPosition]
```

### 2. Integration with Chart Services

#### Sample Data Usage
```python
class ChartService:
    async def get_sample_chart(self, chart_type: str) -> dict:
        """Retrieve sample chart for testing/demo"""
        loader = ChartDataLoader()
        return await loader.load_chart_data(chart_type)
    
    async def validate_chart_structure(self, chart_data: dict) -> bool:
        """Validate incoming chart data against sample format"""
        try:
            ChartData(**chart_data)
            return True
        except ValidationError:
            return False
```

#### Test Data Integration
```python
# Used in test cases for consistent testing
class TestChartGeneration:
    async def test_d9_interpretation(self):
        sample_d9 = await ChartDataLoader().load_chart_data("d9")
        result = await d9_interpreter.interpret(sample_d9)
        assert result.interpretation is not None
        assert result.key_insights is not None
```

## Data Quality and Accuracy

### 1. Astronomical Precision

#### Degree Format Standards
- **Format**: `"8° 20' 17\""` (Unicode degree symbol)
- **Precision**: Seconds-level accuracy for precise calculations
- **Validation**: Astronomical software cross-verification

#### Calculation Parameters
```json
{
    "notes": {
        "ayanamsa": "Lahiri",
        "ayanamsa_value": "23.582335",
        "chart_type": "Navamsa (D9)",
        "house_system": "Whole Sign"
    }
}
```

### 2. Consistency Standards

#### Nakshatra System
- **27 Nakshatras**: Ashwini through Revati
- **4 Padas**: Each nakshatra divided into 4 padas
- **Cross-Reference**: Planeta position → Nakshatra → Pada calculation

#### Sign and House Correlation
```python
SIGN_TO_HOUSE_MAPPING = {
    "Aries": 1, "Taurus": 2, "Gemini": 3, "Cancer": 4,
    "Leo": 5, "Virgo": 6, "Libra": 7, "Scorpio": 8,
    "Sagittarius": 9, "Capricorn": 10, "Aquarius": 11, "Pisces": 12
}
```

## Usage Guidelines

### 1. Development and Testing

#### Demo Data Usage
```python
# For demonstration purposes
async def demo_chart_analysis():
    sample_charts = await ChartDataLoader().load_sample_charts()
    
    # Demo D9 analysis
    d9_analysis = await D9Interpreter().analyze(sample_charts["d9"])
    
    # Demo Ashtakavarga scoring
    av_scores = await AshtakavargaService().calculate_scores(
        sample_charts["astakavarga"]
    )
    
    return {
        "navamsa_insights": d9_analysis,
        "ashtakavarga_scores": av_scores
    }
```

#### Testing Framework Integration
```python
@pytest.fixture
def sample_d9_chart():
    return ChartDataLoader().load_chart_data("d9")

@pytest.fixture  
def sample_astakavarga():
    return ChartDataLoader().load_chart_data("astakavarga")

async def test_chart_interpretation_pipeline(sample_d9_chart):
    """Test complete interpretation pipeline"""
    result = await chart_orchestrator.process_chart(
        chart_data=sample_d9_chart,
        chart_type="d9"
    )
    assert result.success is True
```

### 2. API Development

#### Sample Response Format
```python
@router.get("/charts/sample/{chart_type}")
async def get_sample_chart(chart_type: str):
    """Return sample chart data for API testing"""
    valid_types = ["d9", "d10", "astakavarga", "dasha"]
    if chart_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid chart type")
    
    chart_data = await ChartDataLoader().load_chart_data(chart_type)
    return {
        "chart_type": chart_type,
        "data": chart_data,
        "is_sample": True
    }
```

### 3. Data Format Evolution

#### Version Control
```python
CHART_DATA_VERSION = "1.0"

class ChartDataMigration:
    async def migrate_to_v2(self, v1_data: dict) -> dict:
        """Migrate chart data to newer format versions"""
        # Migration logic for format changes
        pass
    
    async def validate_version_compatibility(self, data: dict) -> bool:
        """Check if data format is compatible with current version"""
        return data.get("format_version", "1.0") == CHART_DATA_VERSION
```

## Performance Considerations

### 1. File Loading Optimization

#### Caching Strategy
```python
from functools import lru_cache

class OptimizedChartDataLoader:
    @lru_cache(maxsize=128)
    async def load_cached_chart_data(self, chart_type: str) -> dict:
        """Cache frequently accessed sample charts"""
        return await self.load_chart_data(chart_type)
```

### 2. Memory Management

#### Lazy Loading
```python
class LazyChartDataLoader:
    def __init__(self):
        self._cached_charts = {}
    
    async def get_chart_data(self, chart_type: str) -> dict:
        """Load chart data only when needed"""
        if chart_type not in self._cached_charts:
            self._cached_charts[chart_type] = await self.load_chart_data(chart_type)
        return self._cached_charts[chart_type]
```

## Future Enhancements

### 1. Data Expansion
- **Additional Chart Types**: D60, D12, D16 divisional charts
- **Multiple Birth Data**: Various geographical and time samples
- **Rectification Examples**: Time correction sample data

### 2. Format Improvements
- **Schema Validation**: JSON Schema definitions
- **Metadata Enrichment**: Source attribution, calculation notes
- **Internationalization**: Multi-language sign/nakshatra names

### 3. Integration Features
- **Dynamic Loading**: Database-backed sample data
- **User Contributions**: Community-contributed sample charts
- **Automated Updates**: Fresh calculation updates from Astro Engine

This charts_data directory serves as the foundational reference for chart data structures, testing scenarios, and development workflows within the Astro Ratan application.
