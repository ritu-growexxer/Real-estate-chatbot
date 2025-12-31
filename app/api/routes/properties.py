from fastapi import APIRouter
from app.schemas.property import SavePropertyRequest
from app.services.property_services import PropertyService

router = APIRouter()
service = PropertyService()


@router.get("/saved")
def get_saved_properties(user_id:str):
    return service.get_saved_properties(user_id)


@router.get("/details")
def get_property_details(user_id:str, property_id:str):
    return service.get_property_details(user_id,property_id)


@router.post("/save")
def save_property(request: SavePropertyRequest):
    return service.save_property(
        request.session_id,
        request.user_id,
        request.property_id
    )
