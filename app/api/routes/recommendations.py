from fastapi import APIRouter
from app.schemas.recommendation import (
    RemoveRecommendationRequest,
    FormRecommendationRequest,
    RefreshRecommendationRequest
)
from app.services.recommendation_service import RecommendationService

router = APIRouter()
service = RecommendationService()


@router.delete("/remove")
def remove_recommendation(request: RemoveRecommendationRequest):
    return service.remove_recommendation(
        request.user_id,
        request.property_id
    )


@router.post("/form")
def get_recommendations_from_form(request: FormRecommendationRequest):
    return service.process_form(
        request.session_id,
        request.user_id,
        {
            "purpose": request.purpose,
            "propertyType": request.propertyType,
            "location": request.location,
            "city": request.city,
            "budget": request.budget,
            "minBudget": request.minBudget,
            "maxBudget": request.maxBudget,
            "bedrooms": request.bedrooms,
            "amenities": request.amenities,
            "commute": request.commute,
            "furnishing": request.furnishing,
        }
    )


@router.post("/refresh")
def refresh_recommendations(request: RefreshRecommendationRequest):
    return service.refresh_recommendations(
        request.session_id,
        request.user_id,
        request.previous_recommendations
    )
