from pydantic import BaseModel


class ChatInquiryRequest(BaseModel):
    session_id: str
    user_id: str
    user_message: str
