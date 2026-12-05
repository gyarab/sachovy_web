from typing import List

from fastapi import APIRouter, Query
from fastapi.params import Depends

from backend.api.dependencies import get_current_admin, get_admin_service
from backend.docs.admin import AdminDocumentation
from backend.schemas.admin import ComplaintsResponseSchema, ShortComplaintSchema
from backend.services.admin import AdminService

router = APIRouter(prefix="/admin", tags=["Admin"])

@router.get("/complaints/pending",
            response_model=List[ShortComplaintSchema],
            **AdminDocumentation.get_pending_complaints)
async def get_pending_complaints(admin = Depends(get_current_admin),
                         service: AdminService = Depends(get_admin_service),
                                 limit: int = Query(default=10,ge=1, le=100),
                                 offset: int = Query(default=0, ge=0)):
    complaints = await service.get_pending_complaints(limit=limit, offset=offset)
    return complaints