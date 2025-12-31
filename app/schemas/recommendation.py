from pydantic import BaseModel
from typing import List, Dict, Any
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel


class RemoveRecommendationRequest(BaseModel):
    user_id: str
    property_id: str



class PurposeEnum(str, Enum):
    BUY = "Buy"
    RENT = "Rent"
    INVESTMENT = "Investment"


class PropertyTypeEnum(str, Enum):
    APARTMENT = "Apartment"
    VILLA = "Villa"
    PLOT = "Plot"
    STUDIO = "Studio"


class AmenityEnum(str, Enum):
    PARKING = "Parking"
    GYM = "Gym"
    POOL = "Pool"
    LIFT = "Lift"
    SECURITY = "Security"
    METRO = "Metro"



class FormRecommendationRequest(BaseModel):
    session_id: str
    user_id: str

    purpose: Optional[PurposeEnum] = None
    propertyType: Optional[PropertyTypeEnum] = None
    location: Optional[List[str]] = []
    city: Optional[str] = None
    budget: Optional[str] = None
    minBudget: Optional[str] = None
    maxBudget: Optional[str] = None
    bedrooms: Optional[List[str]] = []
    amenities: Optional[List[AmenityEnum]] = []
    commute: Optional[List[str]] = []
    furnishing: Optional[str] = None



class RefreshRecommendationRequest(BaseModel):
    session_id: str
    user_id: str
    previous_recommendations: List[str]
