import uuid
import io

from typing import Annotated
from uuid import UUID

from pathlib import Path as path
from fastapi import APIRouter, HTTPException, UploadFile, File, BackgroundTasks
from fastapi import Response
from fastapi.params import Cookie, Depends, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession

from PIL import Image, UnidentifiedImageError

from backend.api.dependencies import get_session, get_current_user, get_user_service, get_game_service
from backend.db.storage import storage
from backend.docs.user import UserDocumentation
from backend.schemas.game import PaginatedGamesResponse
from backend.schemas.user import UserRegistrationSchema, UserResponseSchema, UserCredsSchema, ChangeNameSchema, \
    ChangePasswordSchema, VerifyEmailSchema, ComplaintSchema, ResetPasswordSchema, VerifyResetSchema
from backend.services.email import EmailService
from backend.services.game import GameService
from backend.services.user import UserService


MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
AVATARS_DIR = path("backend/media/avatars")
router = APIRouter(prefix="/users",tags=["User"])


@router.post(
    "/registration", **UserDocumentation.registration,
)
async def user_registration(
    user: UserRegistrationSchema,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    service = UserService(session)
    code = await service.prepare_registration(user)
    background_tasks.add_task(
        EmailService.send_verification_email,
        user.email,
        code,
    )
    return {"message": "Verification code sent to email"}


@router.post(
    "/registration/verify",
    response_model=UserResponseSchema,
    **UserDocumentation.registration_verify
)
async def verify_registration(
    payload: VerifyEmailSchema,
    response: Response,
    session: AsyncSession = Depends(get_session),
):
    service = UserService(session)
    user, session_id = await service.verify_registration(payload)

    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="lax",
    )
    return user

@router.post("/reset_password", **UserDocumentation.reset_password)
async def reset_password(payload: ResetPasswordSchema,
                         background_tasks: BackgroundTasks,
                         service: UserService = Depends(get_user_service)):
    code = await service.reset_password(email=payload.email)
    background_tasks.add_task(
        EmailService.send_reset_password_email,
        payload.email,
        code,
    )
    return {"message": "Verification code sent to email"}

@router.post("/reset_password/verify", **UserDocumentation.verify_reset_password)
async def verify_reset_password(payload: VerifyResetSchema,
                                service: UserService = Depends(get_user_service)):
    await service.verify_reset(payload)
    return {"message": "Password reset successful"}
@router.post(
    "/auth/login",
    **UserDocumentation.login,
)
async def user_login(
    user: UserCredsSchema,
    response: Response,
    session: AsyncSession = Depends(get_session),
):
    service = UserService(session)
    session_id = await service.auth(user)

    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="lax",
    )

    return {"success": True}


@router.post(
    "/auth/logout",
    **UserDocumentation.logout
)
async def user_logout(
    response: Response,
    session_id=Cookie(None),
):
    if session_id is None:
        raise HTTPException(
            status_code=401,
            detail="User not authorized",
        )

    response.delete_cookie(key="session_id")
    await storage.delete(f"session_id:{session_id}")

    return {"success": True}


@router.get(
    "/current_user",
    response_model=UserResponseSchema,
    **UserDocumentation.current_user
)
async def me(
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
):
    service = UserService(session)
    user = await service.get_user_by_id(current_user)
    return user


@router.get(
    "/users/{user_id}",
    response_model=UserResponseSchema,
    **UserDocumentation.get_user
)
async def get_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    service = UserService(session)
    user = await service.get_user_by_id(user_id)
    return user


@router.patch(
    "/users/change_name",
    **UserDocumentation.change_name
)
async def change_name(
    new_name: ChangeNameSchema,
    current_user: UUID = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    await service.change_username(current_user, new_name.name)
    return {"success": True}


@router.post(
    "/avatar",
    response_model=UserResponseSchema,
    **UserDocumentation.upload_avatar
)
async def upload_avatar(
    file: UploadFile = File(...),
    service: UserService = Depends(get_user_service),
    current_user_id: uuid.UUID = Depends(get_current_user),
):
    contents = await file.read()

    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File too large (max 5 MB)",
        )

    try:
        image = Image.open(io.BytesIO(contents))
        image = image.convert("RGB")
        image.thumbnail((256, 256))
    except UnidentifiedImageError:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file",
        )

    filename = f"{uuid.uuid4().hex}.webp"
    filepath = AVATARS_DIR / filename
    image.save(filepath, format="WEBP", quality=85)

    user = await service.update_avatar(
        current_user_id,
        f"/backend/media/avatars/{filename}",
    )
    return user


@router.patch(
    "/users/change_password",
    **UserDocumentation.change_password
)
async def change_password(
    schema: ChangePasswordSchema,
    service: UserService = Depends(get_user_service),
    current_user: UUID = Depends(get_current_user),
):
    await service.change_password(
        user_id=current_user,
        old_password=schema.old_password,
        new_password=schema.new_password,
        confirm_password=schema.confirm_password,
    )
    return {"success": True}


@router.get(
    "/leaderboard",
    **UserDocumentation.leaderboard
)
async def get_leaderboard(
    service: UserService = Depends(get_user_service),
    current_user: UUID = Depends(get_current_user),
):
    leaderboard = await service.get_leaderboard(current_user)
    return leaderboard


@router.get(
    "/games",
    response_model=PaginatedGamesResponse,
    **UserDocumentation.user_games
)
async def get_user_games(
    service: GameService = Depends(get_game_service),
    current_user: UUID = Depends(get_current_user),
    limit: Annotated[
        int,
        Query(
            ge=1,
            le=100,
            description="Maximální počet her na stránce (1–100).",
        ),
    ] = 20,
    offset: Annotated[
        int,
        Query(
            ge=0,
            description="Počet záznamů přeskočených od začátku seznamu.",
        ),
    ] = 0,
):
    return await service.get_user_games(
        current_user,
        limit=limit,
        offset=offset,
    )

@router.post("/{suspect_id}/complaint", **UserDocumentation.set_complaint)
async def set_complaint(suspect_id,
                        data: ComplaintSchema,
                        current_user: UUID = Depends(get_current_user),
                        service: UserService = Depends(get_user_service)):
    await service.set_complaint(current_user=current_user, suspect_id=suspect_id, data=data)
    return {"Success": True}