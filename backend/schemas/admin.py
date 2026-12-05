import uuid
from typing import Literal, List
from uuid import UUID

from datetime import datetime
from pydantic import EmailStr
from pydantic import BaseModel


class PlayerInfoSchema(BaseModel):
    id: UUID
    name: str
    avatar_url: str | None
    email: EmailStr
    elo: int
    wins: int
    losses: int
    draws: int
    is_banned: bool
    ban_reason: str | None
    is_muted: bool
    mute_reason: str | None
    created_at: datetime

class MessageInfoSchema(BaseModel):
    id: UUID
    sender: PlayerInfoSchema
    text: str

class GameInfoSchema(BaseModel):
    id: UUID
    white_player_id: UUID
    black_player_id: UUID
    termination: str
    winner: PlayerInfoSchema | None
    messages: List[MessageInfoSchema]
    pgn_moves: str | None
    score: str | None
    is_rated: bool
    time_control: str
    created_at: str
    started_at: str | None
    finished_at: str | None

class ShortComplaintSchema(BaseModel):
    id: UUID
    type: str
    sender_id: UUID
    suspect_id: UUID
    game_id: UUID | None
    message_id: UUID | None
    reason: str
    status: str
    reviewed_by: EmailStr | None
    created_at: datetime

class ComplaintResponseSchema(BaseModel):
    id: UUID
    type: str
    status: str
    sender: PlayerInfoSchema
    suspect: PlayerInfoSchema
    game: GameInfoSchema | None
    message: MessageInfoSchema | None
    reason: str
    reviewed_by: EmailStr | None
    created_at: datetime

class ComplaintSolutionSchema(BaseModel):
    result: Literal["resolved", "rejected"]

class UserPunishmentSchema(BaseModel):
    reason: str