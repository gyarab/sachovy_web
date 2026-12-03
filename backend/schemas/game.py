from uuid import UUID
from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, ConfigDict, Field

class GameCreateSchema(BaseModel):
    """
    Schéma pro vytvoření nové herní místnosti.
    """

    opponent_id: Optional[UUID] = Field(
        default=None,
        title="Identifikátor soupeře",
        description="""
        UUID uživatele, kterého chce tvůrce hry pozvat.

        - Pokud je hodnota zadána, vytvoří se soukromá hra.
        - Soupeř musí být v seznamu přátel tvůrce hry.
        - Pokud hodnota není zadána, vytvoří se veřejná hra.
        """,
        examples=["123e4567-e89b-12d3-a456-426614174000"],
    )

    color: Literal["white", "black", "random"] = Field(
        default="random",
        title="Barva figur",
        description="""
        Určuje barvu figur, za kterou bude hrát tvůrce hry.

        Povolené hodnoty:
        - white – bílé figury.
        - black – černé figury.
        - random – náhodný výběr barvy.
        """,
    )

    time_control: str = Field(
        default="600+0",
        pattern=r"^\d+\+\d+$",
        title="Časová kontrola",
        description="""
        Časová kontrola hry ve formátu sekundy+increment.

        První hodnota určuje počáteční čas hráče v sekundách.
        Druhá hodnota určuje přírůstek času po každém tahu.

        Příklady:
        - 600+0 – 10 minut bez přírůstku.
        - 180+2 – 3 minuty s přírůstkem 2 sekundy.
        - 300+5 – 5 minut s přírůstkem 5 sekund.
        """,
        examples=["600+0", "180+2", "300+5"],
    )

    is_rated: bool = Field(
        default=True,
        title="Hodnocená hra",
        description="""
        Určuje, zda bude hra vedena jako hodnocená.

        - true – hra je hodnocená.
        - false – hra není hodnocená.
        """,
    )


class GameResponse(BaseModel):
    """
    Schéma odpovědi obsahující informace o herní místnosti.
    """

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
    """
    Schéma stránkované odpovědi obsahující seznam her.
    """

    items: list[GameResponse] = Field(
        description="Seznam her odpovídajících zadaným parametrům."
    )

    total: int = Field(
        description="Celkový počet her odpovídajících dotazu."
    )

    limit: int = Field(
        description="Maximální počet her vrácených v jedné odpovědi."
    )

    offset: int = Field(
        description="Počet přeskočených záznamů od začátku seznamu."
    )


