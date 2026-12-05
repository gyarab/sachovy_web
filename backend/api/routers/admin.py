from typing import List
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.params import Depends

from backend.api.dependencies import get_current_admin, get_admin_service
from backend.docs.admin import AdminDocumentation
from backend.schemas.admin import ComplaintResponseSchema, ShortComplaintSchema, ComplaintSolutionSchema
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

@router.get("/complaints/{complaint_id}", response_model=ComplaintResponseSchema)
async def get_complaint(complaint_id: UUID, admin = Depends(get_current_admin),
                        service: AdminService = Depends(get_admin_service)):
    complaint = await service.get_complaint(complaint_id)
    return complaint

@router.patch("/complaints/{complaint_id}/solution")
async def complaint_solution(data: ComplaintSolutionSchema, complaint_id: UUID, admin = Depends(get_current_admin),
                             service: AdminService = Depends(get_admin_service)):
    await service.complaint_solution(admin=admin, complaint_id=complaint_id, result=data.result)
    return {"Success": True}

