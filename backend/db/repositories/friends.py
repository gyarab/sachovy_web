import uuid

from sqlalchemy.orm import joinedload

from backend.db.models import User, Friendship
from sqlalchemy import select, or_, and_

class FriendsRepository:
    def __init__(self, session):
        self.session = session

    async def get_user_friendships(self, user_id: uuid.UUID) -> list[Friendship]:
        stmt = (
            select(Friendship)
            .options(
                joinedload(Friendship.requester),
                joinedload(Friendship.addressee),
            )
            .where(
                and_(
                    Friendship.status == "accepted",
                    or_(
                        Friendship.requester_id == user_id,
                        Friendship.addressee_id == user_id,
                    ),
                )
            )
            .order_by(Friendship.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_user_requests(self, user_id: uuid.UUID) -> list[Friendship]:
        stmt = (
            select(Friendship)
            .options(
                joinedload(Friendship.requester),
                joinedload(Friendship.addressee),
            )
            .where(
                and_(
                    Friendship.status == "pending", Friendship.addressee_id == user_id
                )
            )
        ).order_by(Friendship.created_at.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def send_request(self, user: User, friend: User):
        self.session.add(Friendship(requester=user, addressee=friend))
        await self.session.flush()

    async def check_exist_request(self, user_id: uuid.UUID, friend_id: uuid.UUID):
        stmt = select(Friendship).where(or_(and_(Friendship.requester_id == friend_id, Friendship.addressee_id == user_id),
                                            and_(Friendship.addressee_id == friend_id, Friendship.requester_id == user_id)))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def accept_request(self, request: Friendship):
        request.status = "accepted"
        await self.session.flush()

    async def delete_request(self, request: Friendship):
        await self.session.delete(request)
        await self.session.flush()

    async def block_user(self, request: Friendship):
        request.status = "blocked"
        await self.session.flush()

    async def commit(self):
        await self.session.commit()