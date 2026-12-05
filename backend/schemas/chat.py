from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

class MessageSchema(BaseModel):
    text: str = Field(min_length=1, max_length=1000, description="text zpravy", examples=["ahoj", "ahoj, jak se mas?"])

class SenderInfoSchema(BaseModel):
    id: UUID
    name: str
    avatar_url: Optional[str]

class MessageResponseSchema(MessageSchema):
    id: UUID
    sender: SenderInfoSchema
    game_id: UUID
    text: str
    created_at: datetime