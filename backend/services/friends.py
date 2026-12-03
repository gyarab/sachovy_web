from urllib import request
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.status import HTTP_403_FORBIDDEN, HTTP_404_NOT_FOUND

from backend.db.repositories.friends import FriendsRepository
from backend.services.user import UserService


class FriendsService:
    def __init__(self, session):
        self.repo = FriendsRepository(session)
        self.user_service = UserService(session)

    async def get_user_friends(self, current_user_id: UUID) -> list[dict]:
        friendships = await self.repo.get_user_friendships(current_user_id)

        friends_list = []
        for f in friendships:
            friend_user = f.addressee if f.requester_id == current_user_id else f.requester
            friends_list.append({
                "friend": friend_user,
                "created_at": f.created_at,
            })

        return friends_list

    async def get_user_requests(self, current_user_id: UUID) -> list[dict]:
        requests = await self.repo.get_user_requests(current_user_id)
        requests_list = []
        for r in requests:
            requests_list.append({
                "requester": r.requester,
                "created_at": r.created_at
            })
        return requests_list

    async def add_request(self, current_user: UUID, friend_id: UUID):
        user = await self.user_service.get_user_by_id(current_user)

        if user is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="User not found")

        if str(current_user) == str(friend_id):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You cannot add yourself as a friend")

        friend = await self.user_service.get_user_by_id(friend_id)

        if friend is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Friend not found")
        request = await self.repo.check_exist_request(user.id, friend.id)

        if request is not None:
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't send request for this user")

        await self.repo.send_request(user, friend)
        await self.repo.commit()
        return

    async def accept_request(self, current_user: UUID, friend_id: UUID):
        request = await self.repo.check_exist_request(current_user, friend_id)

        if request is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Request not found")

        if request.status != "pending":
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't accept this request")

        if str(current_user) != str(request.addressee_id):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't accept your own request")

        await self.repo.accept_request(request)
        await self.repo.commit()

    async def remove_friend(self, current_user: UUID, friend_id: UUID):
        request = await self.repo.check_exist_request(current_user, friend_id)

        if request is None or request.status != "accepted":
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Friend not found")

        await self.repo.delete_request(request)
        await self.repo.commit()

    async def decline_request(self, current_user: UUID, friend_id: UUID):
        request = await self.repo.check_exist_request(current_user, friend_id)

        if request is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Request not found")

        if request.status != "pending":
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't decline this request")

        if str(current_user) != str(request.addressee_id):
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You can't decline your own request")

        await self.repo.delete_request(request)
        await self.repo.commit()

    async def block_user(self, current_user: UUID, friend_id: UUID):
        request = await self.repo.check_exist_request(current_user, friend_id)

        if request is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Request not found")

        if request.status == "blocked":
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="You're already blocked this user")

        if request.status == "accepted":
            raise HTTPException(status_code=HTTP_403_FORBIDDEN, detail="User is already your friend")

        await self.repo.block_user(request)
        await self.repo.commit()

    async def unblock_user(self, current_user: UUID, friend_id: UUID):
        request = await self.repo.check_exist_request(user_id=current_user, friend_id=friend_id)
        if request is None or request.status != "blocked":
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="User not found in your black list")

        await self.repo.delete_request(request)
        await self.repo.commit()