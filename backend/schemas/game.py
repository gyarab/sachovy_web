from uuid import UUID
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, ConfigDict, Field



class GameCreateSchema(BaseModel):
    opponent_id: Optional[UUID] = Field(default="123e4567-e89b-12d3-a456-426614174000",
        description="ID soupere. Funguje jenom kdyz souper je ve friend listu usera. Lze nechat prazdny",
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )
    color: Literal["white", "black", "random"] = Field(
        default="random",
        description="Barva figur tvurce hry (white, black, random)",
    )
    time_control: str = Field(
        default="600+0",
        pattern=r"^\d+\+\d+$",
        description="Casova kontrola ve formatu sekundy+increment (napr. 180+2)",
    )
    is_rated: bool = Field(default=True)

class GameResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    white_player_id: Optional[UUID] = None
    black_player_id: Optional[UUID] = None
    winner_id: Optional[UUID] = None

    fen: str
    pgn_moves: Optional[str] = None
    status: str
    result: Optional[str] = None
    termination: Optional[str] = None
    draw_offered_by: Optional[UUID] = None

    is_privated: bool
    is_rated: bool
    white_elo: Optional[int] = None
    black_elo: Optional[int] = None
    white_elo_diff: Optional[int] = None
    black_elo_diff: Optional[int] = None

    time_control: str
    white_time_left_ms: int
    black_time_left_ms: int
    last_move_at: Optional[datetime] = None

    created_at: datetime
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None

class PaginatedGamesResponse(BaseModel):
    items: list[GameResponse]
    total: int
    limit: int
    offset: int

