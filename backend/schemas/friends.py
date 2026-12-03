from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

class FriendSchema(BaseModel):
    id: UUID
    name: str
    avatar_url: Optional[str] = None
    elo: int

class FriendshipResponseSchema(BaseModel):
    friend: FriendSchema
    created_at: datetime

class RequestResponseSchema(BaseModel):
    requester: FriendSchema
    created_at: datetime