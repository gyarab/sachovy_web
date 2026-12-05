from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from backend.db.models import Complaint, User


class AdminRepository:
    def __init__(self, session):
        self.session = session

    async def get_pending_complaints(self, limit, offset):
        stmt = (
            select(Complaint)
            .options(
                joinedload(Complaint.game),
                joinedload(Complaint.message),
                joinedload(Complaint.sender),
                joinedload(Complaint.suspect),
            )).where(Complaint.status == "pending").limit(limit).offset(offset).order_by(Complaint.created_at.desc())
        complaints = await self.session.execute(stmt)
        return complaints.scalars().all()

    async def get_complaint_by_id(self, complaint_id):
        stmt = (
            select(Complaint)
            .options(
                joinedload(Complaint.game),
                joinedload(Complaint.message),
                joinedload(Complaint.sender),
                joinedload(Complaint.suspect),
            )).where(Complaint.id == complaint_id)
        complaint = await self.session.execute(stmt)
        return complaint.scalar_one_or_none()

    async def complaint_solution(self, complaint: Complaint, admin_email: str, result: Literal["resolved", "rejected"]):
        complaint.status = result
        complaint.reviewed_by = admin_email
        await self.session.flush()

    async def ban_user(self, user: User, reason: str):
        user.is_banned = True
        user.ban_reason = reason
        await self.session.flush()

    async def unban_user(self, user: User):
        user.is_banned = False
        user.ban_reason = None
        await self.session.flush()

    async def mute_user(self, user: User, reason: str):
        user.is_muted = True
        user.mute_reason = reason
        await self.session.flush()

    async def unmute_user(self, user: User):
        user.is_muted = False
        user.mute_reason = None
        await self.session.flush()



    async def commit(self):
        await self.session.commit()