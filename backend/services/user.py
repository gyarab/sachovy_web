import json
import secrets
import uuid
from typing import Literal

from pathlib import Path as path
from fastapi import HTTPException, Cookie
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.auth.hash import hash_password, verify_password
from backend.db.models import User, Complaint
from backend.db.repositories.chat import ChatRepository
from backend.db.repositories.game import GameRepository
from backend.db.repositories.user import UserRepository
from backend.db.storage import storage
from backend.schemas.user import UserRegistrationSchema, UserCredsSchema, VerifyEmailSchema, ComplaintSchema, \
    VerifyResetSchema


class UserService:
    def __init__(self, session: AsyncSession):
        self.repo = UserRepository(session)
        self.game_repo = GameRepository(session)
        self.chat_repo = ChatRepository(session)

    async def prepare_registration(self, schema: UserRegistrationSchema) -> str:
        if await self.repo.get_user_by_email(email=schema.email) is not None:
            raise HTTPException(status_code=409, detail="Email already registered")
        previous_code = await storage.get(f"reg_verify:{schema.email}")
        if previous_code is not None:
            ttl = await storage.ttl(f"reg_verify:{schema.email}")
            raise HTTPException(status_code=400, detail=f"Registration already in progress."
                                                        f" Please wait {ttl} seconds and try again")
        code = f"{secrets.randbelow(1000000):06d}"
        pending_data = {
            "name": schema.name,
            "email": schema.email,
            "hash_password": hash_password(schema.password),
            "code": code,
            "attempts": 0,
        }

        await storage.set(
            f"reg_verify:{schema.email}",
            json.dumps(pending_data),
            ex=600,
        )
        return code

    async def verify_registration(self, schema: VerifyEmailSchema) -> tuple[User, str]:
        redis_key = f"reg_verify:{schema.email}"
        raw_data = await storage.get(redis_key)

        if raw_data is None:
            raise HTTPException(status_code=400, detail="Verification code expired or not found")

        data = json.loads(raw_data)

        if data["attempts"] >= 5:
            await storage.delete(redis_key)
            raise HTTPException(status_code=429, detail="Too many failed attempts. Please register again")

        if data["code"] != schema.code:
            data["attempts"] += 1
            ttl = await storage.ttl(redis_key)
            await storage.set(redis_key, json.dumps(data), ex=ttl)
            raise HTTPException(status_code=400, detail="Invalid verification code")

        model = User(
            name=data["name"],
            email=data["email"],
            hash_password=data["hash_password"],
        )
        user = await self.repo.create_user(model)
        await self.repo.commit()

        await storage.delete(redis_key)
        session_id = str(uuid.uuid4())
        await storage.set(f"session_id:{session_id}", str(user.id), ex=3600)

        return user, session_id

    async def reset_password(self, email: str):
        user = await self.repo.get_user_by_email(email)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        previous_code = await storage.get(f"reset_password:{email}")
        if previous_code is not None:
            ttl = await storage.ttl(f"reset_password:{email}")
            raise HTTPException(status_code=400, detail=f"Password reset already in progress."
                                                        f" Please wait {ttl} seconds and try again")
        code = f"{secrets.randbelow(1000000):06d}"
        pending_data = {
            "email": email,
            "code": code,
            "attempts": 0,
        }
        await storage.set(
            f"reset_password:{email}",
            json.dumps(pending_data),
            ex=600,
        )
        return code

    async def verify_reset(self, schema: VerifyResetSchema):
        user = await self.repo.get_user_by_email(schema.email)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        redis_key = f"reset_password:{schema.email}"
        raw_data = await storage.get(redis_key)

        if raw_data is None:
            raise HTTPException(status_code=400, detail="Verification code expired or not found")

        data = json.loads(raw_data)

        if data["attempts"] >= 5:
            await storage.delete(redis_key)
            raise HTTPException(status_code=429, detail="Too many failed attempts. Please register again")

        if data["code"] != schema.code:
            data["attempts"] += 1
            ttl = await storage.ttl(redis_key)
            await storage.set(redis_key, json.dumps(data), ex=ttl)
            raise HTTPException(status_code=400, detail="Invalid verification code")

        if schema.new_password != schema.confirm_password:
            raise HTTPException(status_code=400, detail="Passwords do not match")

        await self.repo.change_password(user, hash_password(schema.new_password))
        await self.repo.commit()
        await storage.delete(redis_key)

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

        if user.is_banned:
            raise HTTPException(status_code=403, detail="Your account is banned")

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

    async def set_complaint(self, current_user: uuid.UUID, suspect_id: uuid.UUID, data: ComplaintSchema):
        if current_user == suspect_id:
            raise HTTPException(status_code=400, detail="You cannot complain about yourself")

        suspect = await self.repo.get_user_by_id(suspect_id)

        if suspect is None:
            raise HTTPException(status_code=404, detail="User not found")

        if data.game_id is not None:
            game = await self.game_repo.get_game_by_id(data.game_id)
            if game is None:
                raise HTTPException(status_code=404, detail="Game not found")
            if str(game.white_player_id) != current_user and str(game.black_player_id) != current_user:
                raise HTTPException(status_code=403, detail="You are not a participant in this game")

        if data.message_id is not None:
            message = await self.chat_repo.get_message_by_id(data.message_id)
            if message is None:
                raise HTTPException(status_code=404, detail="Message not found")
            if str(message.game.white_player_id) != current_user and str(message.game.black_player_id) != current_user:
                raise HTTPException(status_code=403, detail="This message is not from your game")

        complaint = Complaint(type=data.type,
                              sender_id=current_user,
                              suspect_id=suspect_id,
                              game_id=data.game_id,
                              message_id=data.message_id,
                              reason=data.reason)

        await self.repo.create_complaint(complaint)
        await self.repo.commit()