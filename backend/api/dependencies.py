"""Zavislosti pro routery."""
import uuid

from fastapi import Cookie, Depends, Path, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from backend.config.config import config
from backend.db import session as sess
from backend.db.models import User
from backend.db.storage import storage
from backend.services.admin import AdminService
from backend.services.chat import ChatService
from backend.services.friends import FriendsService
from backend.services.game import GameService
from backend.services.user import UserService


async def get_session():
    async with sess.SessionFactory() as session:
        yield session

async def get_current_user(session_id = Cookie(None)):
    user_id = await storage.get(f"session_id:{session_id}")

    if user_id is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    is_banned = await storage.get(f"banned_user:{user_id}")

    if is_banned is not None:
        raise HTTPException(status_code=403, detail="Your account is banned")

    return user_id

async def get_current_admin(current_user: uuid.UUID = Depends(get_current_user),
                            session: AsyncSession = Depends(get_session),):
    user = await UserService(session).get_user_by_id(current_user)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.email not in config.admins.emails:
        raise HTTPException(status_code=403, detail="Forbidden")
    return user


async def get_user_game(
    game_id: uuid.UUID = Path(...),
    current_user: uuid.UUID = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    game = await GameService(session).get_game_by_id(game_id)

    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Game not found"
        )

    user_uuid = uuid.UUID(str(current_user))
    if user_uuid not in (game.black_player_id, game.white_player_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a participant in this game"
        )

    return game

def get_user_service(
    session: AsyncSession = Depends(get_session),
) -> UserService:
    return UserService(session)

def get_game_service(
    session: AsyncSession = Depends(get_session),
) -> GameService:
    return GameService(session)

def get_friends_service(
    session: AsyncSession = Depends(get_session),
) -> FriendsService:
    return FriendsService(session)

def get_chat_service(
    session: AsyncSession = Depends(get_session),
) -> ChatService:
    return ChatService(session)

def get_admin_service(
    session: AsyncSession = Depends(get_session),
) -> AdminService:
    return AdminService(session)