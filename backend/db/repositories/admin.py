from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from backend.db.models import Complaint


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

    async def commit(self):
        await self.session.commit()