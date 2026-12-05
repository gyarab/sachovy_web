import uuid
from datetime import datetime, timezone
from typing import Optional, Literal
from sqlalchemy import ForeignKey, func, text, UniqueConstraint, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship, DeclarativeBase

INITIAL_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(unique=True, nullable=False)
    email: Mapped[str] = mapped_column(unique=True, nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(nullable=True, default=None)
    hash_password: Mapped[str] = mapped_column(nullable=False)

    elo: Mapped[int] = mapped_column(default=1000, server_default=text("1000"), index=True)
    wins: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    losses: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    draws: Mapped[int] = mapped_column(default=0, server_default=text("0"))

    is_banned: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    ban_reason: Mapped[Optional[str]] = mapped_column(nullable=True)
    is_muted: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    mute_reason: Mapped[Optional[str]] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    games_as_white: Mapped[list["Game"]] = relationship(
        back_populates="white_player", foreign_keys="Game.white_player_id"
    )
    games_as_black: Mapped[list["Game"]] = relationship(
        back_populates="black_player", foreign_keys="Game.black_player_id"
    )
    messages: Mapped[list["Message"]] = relationship(
        back_populates="sender", foreign_keys="Message.sender_id"
    )

class Game(Base):
    __tablename__ = "games"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID, primary_key=True, default=uuid.uuid4)

    white_player_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PGUUID, ForeignKey("users.id"), nullable=True, index=True
    )
    black_player_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PGUUID, ForeignKey("users.id"), nullable=True, index=True
    )
    winner_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PGUUID, ForeignKey("users.id"), nullable=True
    )

    fen: Mapped[str] = mapped_column(nullable=False, default=INITIAL_FEN)
    pgn_moves: Mapped[Optional[str]] = mapped_column(nullable=True)


    status: Mapped[str] = mapped_column(nullable=False, default="waiting", index=True)
    score: Mapped[str] = mapped_column(nullable=False, default="0-0")
    termination: Mapped[Optional[str]] = mapped_column(nullable=True)  # "checkmate", "timeout", "resign"
    draw_offered_by: Mapped[Optional[uuid.UUID]] = mapped_column(PGUUID, nullable=True)

    is_privated: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_rated: Mapped[bool] = mapped_column(default=True, nullable=False)
    white_elo: Mapped[Optional[int]] = mapped_column(nullable=True)
    black_elo: Mapped[Optional[int]] = mapped_column(nullable=True)
    white_elo_diff: Mapped[Optional[int]] = mapped_column(nullable=True)
    black_elo_diff: Mapped[Optional[int]] = mapped_column(nullable=True)

    time_control: Mapped[str] = mapped_column(nullable=False, default="600+0")
    white_time_left_ms: Mapped[int] = mapped_column(nullable=False, default=600_000)
    black_time_left_ms: Mapped[int] = mapped_column(nullable=False, default=600_000)
    last_move_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    started_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    white_player: Mapped[Optional["User"]] = relationship(
        foreign_keys=[white_player_id], back_populates="games_as_white"
    )
    black_player: Mapped[Optional["User"]] = relationship(
        foreign_keys=[black_player_id], back_populates="games_as_black"
    )
    winner: Mapped[Optional["User"]] = relationship(foreign_keys=[winner_id])
    messages: Mapped[list["Message"]] = relationship(
        back_populates="game",
        foreign_keys="Message.game_id",
        cascade="all, delete-orphan",
    )
class Friendship(Base):
    __tablename__ = "friendships"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID, primary_key=True, default=uuid.uuid4)

    requester_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    addressee_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    status: Mapped[Literal["pending", "accepted", "blocked"]] = mapped_column(nullable=False, default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    requester: Mapped["User"] = relationship(foreign_keys=[requester_id])
    addressee: Mapped["User"] = relationship(foreign_keys=[addressee_id])

    __table_args__ = (
        UniqueConstraint("requester_id", "addressee_id", name="uq_friendship_pair"),
        CheckConstraint("requester_id != addressee_id", name="ck_no_self_friendship"),
    )

class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID, primary_key=True, default=uuid.uuid4)
    sender_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    game_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID, ForeignKey("games.id", ondelete="CASCADE"), index=True
    )
    text: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)

    sender: Mapped["User"] = relationship(
        foreign_keys=[sender_id], back_populates="messages"
    )
    game: Mapped[Optional["Game"]] = relationship(
        foreign_keys=[game_id],
        back_populates="messages",
    )

class Complaint(Base): # stiznosti
    __tablename__ = "complaints"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID, primary_key=True, default=uuid.uuid4)
    type: Mapped[Literal["cheating", "spam", "insult", "stalling", "other"]] = mapped_column(nullable=False)
    sender_id: Mapped[uuid.UUID] = mapped_column(PGUUID, ForeignKey("users.id"), nullable=False, index=True)
    suspect_id: Mapped[uuid.UUID] = mapped_column(PGUUID, ForeignKey("users.id"), nullable=False, index=True)
    game_id: Mapped[Optional[uuid.UUID]] = mapped_column(PGUUID, ForeignKey("games.id"), nullable=True, index=True)
    message_id: Mapped[Optional[uuid.UUID]] = mapped_column(PGUUID, ForeignKey("messages.id"), nullable=True, index=True)
    reason: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[Literal["pending", "resolved", "rejected"]] = mapped_column(nullable=False, default="pending", index=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)

    sender: Mapped["User"] = relationship(foreign_keys=[sender_id])
    suspect: Mapped["User"] = relationship(foreign_keys=[suspect_id])
    game: Mapped[Optional["Game"]] = relationship(foreign_keys=[game_id])
    message: Mapped[Optional["Message"]] = relationship(foreign_keys=[message_id])

    __table_args__ = (
        CheckConstraint("sender_id != suspect_id", name="ck_no_self_complaint"),
    )