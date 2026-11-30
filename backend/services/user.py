import uuid
from typing import Literal

from pathlib import Path as path
from fastapi import HTTPException, Cookie
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.auth.hash import hash_password, verify_password
from backend.db.models import User
from backend.db.repositories.user import UserRepository
from backend.db.storage import storage
from backend.schemas.user import UserRegistrationSchema, UserCredsSchema


class UserService:
    def __init__(self, session: AsyncSession):
        self.repo = UserRepository(session)

    async def user_register(self, schema: UserRegistrationSchema):
        hash_pw = hash_password(schema.password) # hashujeme heslo
        model = User(name=schema.name, email=schema.email, hash_password=hash_pw)

        email_exist = await self.repo.get_user_by_email(
            email=schema.email) # overime, ci uz uzivatel existuje

        if email_exist is not None:
            raise HTTPException(status_code=409, detail="Email already registered")

        user = await self.repo.create_user(model)

        await self.repo.commit()

        return user

    async def change_password(self, user_id: uuid.UUID, old_password:str, new_password: str, confirm_password: str):
        user = await self.repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        if not verify_password(old_password, user.hash_password):
            raise HTTPException(status_code=401, detail="Incorrect old password")

        if new_password != confirm_password:
            raise HTTPException(status_code=400, detail="Passwords do not match")

        await self.repo.change_password(user, hash_password(new_password))
        await self.repo.commit()
        return user

    async def auth(self, schema: UserCredsSchema, session_id: str | None = Cookie(None)):
        if session_id is not None:
            await storage.delete(f"session_id:{session_id}") # vymazame session, kdyz existuje

        user = await self.repo.get_user_by_email(schema.email)

        if user is None or not verify_password(schema.password, user.hash_password):
            raise HTTPException(status_code=401, detail="Incorrect email or password")

        session_id = str(uuid.uuid4()) # vytvarime novy session_id

        await storage.set("session_id:" + session_id, str(user.id)) # pridavame session do schranky

        return session_id

    async def change_username(self, user_id: uuid.UUID, new_name):
        user = await self.repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        await self.repo.change_username(user, new_name)
        await self.repo.commit()
        return user

    async def update_avatar(self, user_id: uuid.UUID, new_avatar_url: str) -> User:
        user = await self.repo.get_user_by_id(user_id)
        if user is None:
            path(new_avatar_url.lstrip("/")).unlink(missing_ok=True)
            raise HTTPException(status_code=404, detail="User not found")

        old_avatar_url = user.avatar_url

        await self.repo.change_avatar(user, new_avatar_url)
        await self.repo.commit()

        if old_avatar_url and old_avatar_url != new_avatar_url:
            path(old_avatar_url.lstrip("/")).unlink(missing_ok=True)

        return user

    async def get_user_by_id(self, user_id: uuid.UUID):
        user = await self.repo.get_user_by_id(user_id)

        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        return user

    async def get_leaderboard(self, current_user_id: uuid.UUID):
        leaderboard = await self.repo.get_leaderboard(current_user_id)
        return leaderboard

    async def change_user_stat(self, user: User, result: Literal["win", "lose", "draw"], elo_diff: int = 0):
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        if result not in ("win", "lose", "draw"):
            raise HTTPException(status_code=400, detail="Invalid result")

        await self.repo.change_stat(user, result, elo_diff)
        await self.repo.commit()