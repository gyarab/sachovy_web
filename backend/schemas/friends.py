from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class FriendSchema(BaseModel):
    """
    Základní veřejné informace o uživateli v seznamu přátel.
    """

    id: UUID = Field(description="UUID identifikátor uživatele.")
    name: str = Field(description="Uživatelské jméno.")
    avatar_url: Optional[str] = Field(
        default=None,
        description="URL profilového obrázku uživatele.",
    )
    elo: int = Field(description="Aktuální ELO hodnocení uživatele.")


class FriendshipResponseSchema(BaseModel):
    """
    Informace o existujícím přátelství.
    """

    friend: FriendSchema = Field(
        description="Informace o druhém účastníkovi přátelství."
    )
    created_at: datetime = Field(
        description="Datum a čas vytvoření přátelství."
    )


class RequestResponseSchema(BaseModel):
    """
    Informace o příchozí žádosti o přátelství.
    """

    requester: FriendSchema = Field(
        description="Informace o uživateli, který odeslal žádost."
    )
    created_at: datetime = Field(
        description="Datum a čas vytvoření žádosti."
    )
