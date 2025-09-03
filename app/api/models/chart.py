from typing import Optional, Dict, Any, List, Union, Literal
from datetime import datetime
from pydantic import BaseModel, Field


class ChartBase(BaseModel):
    """
    Base model for chart data
    """
    user_id: str = Field(None, description="ID of the user this chart belongs to")
    entity_type: str = Field("USER", description="Type of entity (USER, BUSINESS, PARTNER)")
    chart_type: str = Field("natal", description="Type of astrological chart")
    name: Optional[str] = Field(None, description="Custom name for the chart")


class ChartRequest(BaseModel):
    """
    Model for chart generation request
    """
    user_id: Optional[str] = Field(None, description="ID of the user requesting the chart")
    entity_type: str = Field("USER", description="Type of entity (USER, BUSINESS, PARTNER)")
    business_id: Optional[str] = Field(None, description="Business ID if entity_type is BUSINESS")
    partner_id: Optional[str] = Field(None, description="Partner ID if entity_type is PARTNER")
    birth_date: Optional[str] = Field(None, description="Birth date in YYYY-MM-DD format")
    birth_time: Optional[str] = Field(None, description="Birth time in HH:MM format")
    birth_place: Optional[str] = Field(None, description="Birth place (city, country)")
    birth_location: Optional[str] = Field(None, description="Birth location")
    birth_coordinates: Optional[str] = Field(None, description="Birth coordinates as WKT string")
    timezone_offset: Optional[float] = Field(None, description="Timezone offset in minutes")
    chart_type: Optional[str] = Field("natal", description="Type of astrological chart to generate")
    name: Optional[str] = Field(None, description="Custom name for the chart")
    ayanamsa: Optional[str] = Field("LAHIRI", description="Ayanamsa to use")
    house_system: Optional[str] = Field("WHOLE_SIGN", description="House system to use")
    zodiac_system: Optional[str] = Field("SIDEREAL", description="Zodiac system to use")
    # For transit charts
    transit_date: Optional[str] = Field(None, description="Date for transit chart in YYYY-MM-DD format")
    # For synastry/composite charts
    partner_birth_date: Optional[str] = Field(None, description="Partner's birth date in YYYY-MM-DD format")
    partner_birth_time: Optional[str] = Field(None, description="Partner's birth time in HH:MM format")
    partner_birth_place: Optional[str] = Field(None, description="Partner's birth place (city, country)")
    
    model_config = {
        "extra": "allow"
    }


class PlanetPosition(BaseModel):
    """
    Model for planet position data
    """
    name: str
    sign: str
    degree: float
    house: Optional[int] = None
    retrograde: bool = False


class HousePosition(BaseModel):
    """
    Model for house position data
    """
    house_number: int
    sign: str
    degree: float


class Aspect(BaseModel):
    """
    Model for aspect data
    """
    planet1: str
    planet2: str
    aspect_type: str
    orb: float
    applying: bool


class ChartData(BaseModel):
    """
    Model for chart data
    """
    planets: List[PlanetPosition]
    houses: List[HousePosition]
    aspects: List[Aspect]
    ascendant: Optional[float] = None
    midheaven: Optional[float] = None
    north_node: Optional[float] = None
    south_node: Optional[float] = None


class ChartResponse(ChartBase):
    """
    Model for chart response data
    """
    chart_id: Optional[str] = Field(None, description="Unique chart ID")
    entity_type: Optional[str] = Field(None, description="Type of entity (USER, BUSINESS, PARTNER)")
    business_id: Optional[str] = Field(None, description="Business ID if entity_type is BUSINESS")
    partner_id: Optional[str] = Field(None, description="Partner ID if entity_type is PARTNER")
    birth_date: Optional[str] = Field(None, description="Birth date")
    birth_time: Optional[str] = Field(None, description="Birth time")
    birth_location: Optional[str] = Field(None, description="Birth location")
    birth_coordinates: Optional[str] = Field(None, description="Birth coordinates")
    timezone_offset: Optional[float] = Field(None, description="Timezone offset")
    ayanamsa: Optional[str] = Field(None, description="Ayanamsa used")
    ayanamsa_value: Optional[float] = Field(None, description="Ayanamsa value")
    house_system: Optional[str] = Field(None, description="House system used")
    zodiac_system: Optional[str] = Field(None, description="Zodiac system used")
    ascendant_sign: Optional[str] = Field(None, description="Ascendant sign")
    ascendant_degree: Optional[float] = Field(None, description="Ascendant degree")
    ascendant_degree_formatted: Optional[str] = Field(None, description="Formatted ascendant degree")
    chart_data: Optional[Dict[str, Any]] = Field(None, description="Chart data as JSONB")
    created_at: Optional[datetime] = Field(None, description="Chart creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Chart last update timestamp")
    
    # For compatibility with the API
    id: Optional[str] = None
    
    model_config = {
        "from_attributes": True,  # Updated from orm_mode in Pydantic v2
        "populate_by_name": True,
        "extra": "allow"  # Allow extra fields for flexibility
    }
    
    def __init__(self, **data):
        super().__init__(**data)
        # Map chart_id to id for backward compatibility
        if self.chart_id and not self.id:
            self.id = self.chart_id


class ChartHighlight(BaseModel):
    """
    Model for chart highlight data
    """
    title: str
    description: str
    type: str  # e.g., "strength", "challenge", "opportunity"
    score: Optional[float] = None  # 0-10 rating of significance
    planets: List[str] = []  # List of planets involved
    houses: List[int] = []  # List of houses involved


class ChartHighlightsResponse(BaseModel):
    """
    Model for chart highlights response
    """
    chart_id: str = Field(None, description="ID of the chart")
    user_id: Optional[str] = Field(None, description="ID of the user this chart belongs to")
    entity_type: str = Field("USER", description="Type of entity (USER, BUSINESS, PARTNER)")
    business_id: Optional[str] = Field(None, description="Business ID if entity_type is BUSINESS")
    partner_id: Optional[str] = Field(None, description="Partner ID if entity_type is PARTNER")
    highlights: List[ChartHighlight] = Field([], description="List of chart highlights")
    created_at: Optional[datetime] = Field(None, description="Timestamp when highlights were generated")
    
    # For compatibility with the API
    id: Optional[str] = None
    
    model_config = {
        "extra": "allow"
    }
    
    def __init__(self, **data):
        super().__init__(**data)
        # Map chart_id to id for backward compatibility
        if self.chart_id and not self.id:
            self.id = self.chart_id
