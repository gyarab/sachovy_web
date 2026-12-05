from typing import List
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.params import Depends

from backend.api.dependencies import get_current_admin, get_admin_service
from backend.docs.admin import AdminDocumentation
from backend.schemas.admin import ComplaintResponseSchema, ShortComplaintSchema, ComplaintSolutionSchema, \
    UserPunishmentSchema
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

@router.get("/complaints/{complaint_id}", response_model=ComplaintResponseSchema, **AdminDocumentation.get_complaint)
async def get_complaint(complaint_id: UUID, admin = Depends(get_current_admin),
                        service: AdminService = Depends(get_admin_service)):
    complaint = await service.get_complaint(complaint_id)
    return complaint

@router.patch("/complaints/{complaint_id}/solution", **AdminDocumentation.complaint_solution)
async def complaint_solution(data: ComplaintSolutionSchema, complaint_id: UUID, admin = Depends(get_current_admin),
                             service: AdminService = Depends(get_admin_service)):
    await service.complaint_solution(admin=admin, complaint_id=complaint_id, result=data.result)
    return {"Success": True}

@router.patch("/punishment/{user_id}/ban", **AdminDocumentation.ban_user)
async def ban_user(user_id: UUID, data: UserPunishmentSchema, admin = Depends(get_current_admin),
                   service: AdminService = Depends(get_admin_service)):
    await service.ban_user(user_id=user_id, reason=data.reason)
    return {"Success": True}

@router.patch("/punishment/{user_id}/mute", **AdminDocumentation.mute_user)
async def mute_user(user_id: UUID, data: UserPunishmentSchema, admin = Depends(get_current_admin),
                   service: AdminService = Depends(get_admin_service)):
    await service.mute_user(user_id=user_id, reason=data.reason)
    return {"Success": True}

@router.patch("/punishment/{user_id}/unban", **AdminDocumentation.unban_user)
async def unban_user(user_id: UUID, admin = Depends(get_current_admin),
                   service: AdminService = Depends(get_admin_service)):
    await service.unban_user(user_id=user_id)
    return {"Success": True}

@router.patch("/punishment/{user_id}/unmute", **AdminDocumentation.unmute_user)
async def unmute_user(user_id: UUID, admin = Depends(get_current_admin),
                   service: AdminService = Depends(get_admin_service)):
    await service.unmute_user(user_id=user_id)
    return {"Success": True}
