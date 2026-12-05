from backend.db.repositories.admin import AdminRepository


class AdminService:
    def __init__(self, session):
        self.repo = AdminRepository(session)

    async def get_pending_complaints(self, limit, offset):
        return await self.repo.get_pending_complaints(limit, offset)