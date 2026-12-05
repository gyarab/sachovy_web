from backend.db.repositories.admin import AdminRepository


class AdminService:
    def __init__(self, session):
        self.repo = AdminRepository(session)