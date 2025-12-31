from fastapi import APIRouter
from app.schemas.chat import ChatInquiryRequest
from app.services.chat_service import ChatService

router = APIRouter()
service = ChatService()


@router.post("/inquiry")
def chat_inquiry(request: ChatInquiryRequest):
    return service.handle_inquiry(
        request.session_id,
        request.user_id,
        request.user_message
    )
