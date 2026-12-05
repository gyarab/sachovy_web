import uuid

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from backend.db.models import Message, Game


class ChatRepository:
    def __init__(self, session):
        self.session = session

    async def create_message(self, message: Message):
        self.session.add(message)
        await self.session.flush()
        return message

    async def get_message_by_id(self, message_id: uuid.UUID) -> Message | None:
        stmt = (
            select(Message)
            .options(joinedload(Message.sender))
            .where(Message.id == message_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_game_messages(self, game: Game):
        stmt = (select(Message).where(Message.game_id == game.id)
                .options(joinedload(Message.sender)).order_by(Message.created_at))
        messages = await self.session.execute(stmt)
        return messages.scalars().all()

    async def commit(self):
        await self.session.commit()