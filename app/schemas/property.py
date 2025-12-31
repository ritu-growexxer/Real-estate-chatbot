from pydantic import BaseModel

class SavedPropertiesRequest(BaseModel):
    user_id: str


class PropertyDetailsRequest(BaseModel):
    user_id: str
    property_id: str


class SavePropertyRequest(BaseModel):
    session_id: str
    user_id: str
    property_id: str
