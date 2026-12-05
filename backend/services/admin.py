from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from starlette.status import HTTP_404_NOT_FOUND

from backend.config.config import config
from backend.db.repositories.admin import AdminRepository
from backend.db.repositories.user import UserRepository
from backend.db.storage import storage


class AdminService:
    def __init__(self, session):
        self.repo = AdminRepository(session)
        self.user_repo = UserRepository(session)

    async def get_pending_complaints(self, limit, offset):
        return await self.repo.get_pending_complaints(limit, offset)

    async def get_complaint(self, complaint_id: UUID):
        complaint = await self.repo.get_complaint_by_id(complaint_id)
        if complaint is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Complaint not found")
        return complaint

    async def complaint_solution(self, admin, complaint_id: UUID, result: Literal["resolved", "rejected"]):
        complaint = await self.repo.get_complaint_by_id(complaint_id)

        if complaint is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="Complaint not found")

        if complaint.status != "pending":
            raise HTTPException(status_code=400, detail="Complaint is already resolved or rejected")

        await self.repo.complaint_solution(complaint=complaint, admin_email=admin.email, result=result)
        await self.repo.commit()

    async def ban_user(self, user_id: UUID, reason: str):
        user = await self.user_repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="User not found")

        if user.is_banned is True:
            raise HTTPException(status_code=400, detail="User is already banned")

        if user.email in config.admins.emails:
            raise HTTPException(status_code=400, detail="You cannot ban an admin")

        await self.repo.ban_user(user=user, reason=reason)

        await storage.set(f"banned_user:{user.id}", "1")

        await self.repo.commit()

    async def unban_user(self, user_id: UUID):
        user = await self.user_repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="User not found")

        if user.is_banned is False:
            raise HTTPException(status_code=400, detail="User is not banned")

        await self.repo.unban_user(user=user)

        await storage.delete(f"banned_user:{user.id}")

        await self.repo.commit()

    async def mute_user(self, user_id: UUID, reason: str):
        user = await self.user_repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="User not found")
        if user.is_muted is True:
            raise HTTPException(status_code=400, detail="User is already muted")
        if user.email in config.admins.emails:
            raise HTTPException(status_code=400, detail="You cannot mute an admin")
        await self.repo.mute_user(user=user, reason=reason)
        await self.repo.commit()

    async def unmute_user(self, user_id: UUID):
        user = await self.user_repo.get_user_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=HTTP_404_NOT_FOUND, detail="User not found")

        if user.is_muted is False:
            raise HTTPException(status_code=400, detail="User is not muted")

        await self.repo.unmute_user(user=user)
        await self.repo.commit()