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
            )).where(Complaint.status == "pending").limit(limit).offset(offset)
        complaints = await self.session.execute(stmt)
        return complaints.scalars().all()