import uuid
from fastapi import HTTPException
from starlette.status import HTTP_403_FORBIDDEN

from backend.db.models import Game, Message
from backend.db.repositories.chat import ChatRepository
from backend.db.repositories.user import UserRepository
from backend.schemas.chat import MessageSchema


class ChatService:
    def __init__(self, session):
        self.repo = ChatRepository(session)
        self.user_repo = UserRepository(session)

    async def send_message(self, user_id: uuid.UUID, data: MessageSchema, game: Game):
        if str(game.white_player_id) != user_id and str(game.black_player_id) != user_id:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You are not a participant in this game")

        if game.status == "waiting":
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="Game is not started yet")

        user = await self.user_repo.get_user_by_id(user_id)

        if user.is_muted:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You are muted")

        message = Message(sender_id=user_id, text=data.text, game_id=game.id)
        message = await self.repo.create_message(message=message)
        await self.repo.commit()
        return await self.repo.get_message_by_id(message.id)

    async def get_game_messages(self, game: Game, current_user: uuid.UUID):
        if str(game.white_player_id) != current_user and str(game.black_player_id) != current_user:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You are not a participant in this game")

        messages = await self.repo.get_game_messages(game=game)
        return messages