from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from starlette.status import HTTP_404_NOT_FOUND

from backend.db.repositories.admin import AdminRepository


class AdminService:
    def __init__(self, session):
        self.repo = AdminRepository(session)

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

        await self.repo.complaint_solution(complaint=complaint, admin_email=admin.email, result=result)
        await self.repo.commit()