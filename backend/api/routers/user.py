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

from backend.api.dependencies import get_session, get_current_user
from backend.db.storage import storage
from backend.schemas.game import PaginatedGamesResponse
from backend.schemas.user import UserRegistrationSchema, UserResponseSchema, UserCredsSchema, ChangeNameSchema, \
    ChangePasswordSchema, VerifyEmailSchema
from backend.services.email import EmailService
from backend.services.game import GameService
from backend.services.user import UserService


MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB
AVATARS_DIR = path("backend/media/avatars")
router = APIRouter(prefix="/users",tags=["User"])

@router.post(
    "/registration",
    summary="Odeslani overovaciho kodu na e-mail",
    responses={409: {"description": "Email nebo jmeno uz existuje"}},
)
async def user_registration(
    user: UserRegistrationSchema,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    service = UserService(session)
    code = await service.prepare_registration(user)
    background_tasks.add_task(EmailService.send_verification_email, user.email, code)
    return {"message": "Verification code sent to email"}

@router.post(
    "/registration/verify",
    response_model=UserResponseSchema,
    summary="Potvrzeni registrace kodem z e-mailu",
    responses={400: {"description": "Neplatny nebo expirovany kod"}},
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
        max_age=3600,
        httponly=True,
        samesite="lax",
    )
    return user

@router.post(
    "/auth/login",
    summary="Prihlaseni",
    responses={401: {"description": "Nespravny login nebo heslo"}},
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
    summary="Odhlaseni",
    responses={401: {"description": "Uzivatel neni prihlaseny"}},
)
async def user_logout(response: Response, session_id=Cookie(None)):
    if session_id is None:
        raise HTTPException(status_code=401, detail="User not authorized")

    response.delete_cookie(key="session_id")

    await storage.delete(f"session_id:{session_id}")

    return {"success": True}

@router.get("/current_user", response_model=UserResponseSchema)
async def me(session: AsyncSession = Depends(get_session),
                           current_user= Depends(get_current_user)):
    service = UserService(session)
    user = await service.get_user_by_id(current_user)
    return user

@router.get("/users/{user_id}",
            summary="Ziskani informaci o uzivateli",
            responses={404: {"description": "Uzivatel nenalezen"}},
            response_model=UserResponseSchema)
async def get_user(user_id: UUID, session: AsyncSession = Depends(get_session)):
    service = UserService(session)
    user = await service.get_user_by_id(user_id)
    return user

@router.patch("/users/change_name", summary="Uprava jmena uzivatele")
async def change_name(new_name: ChangeNameSchema, session: AsyncSession = Depends(get_session),
                      current_user: UUID = Depends(get_current_user) ):
    service = UserService(session)
    await service.change_username(current_user, new_name)
    return (
        {"success": True},
    )

@router.post("/avatar", response_model=UserResponseSchema, description="Zmena fotky uzivatele")
async def upload_avatar(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    current_user_id: uuid.UUID = Depends(get_current_user),
):
    # 1. overujeme velikost souboru
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB)")

    # 2. otevirame a zmensujeme pomoci Pillow
    try:
        image = Image.open(io.BytesIO(contents))
        image = image.convert("RGB")
        image.thumbnail((256, 256))  # zmensujeme do 256x256
    except UnidentifiedImageError:
        raise HTTPException(status_code=400, detail="Invalid image file")

    # 3. ulozime soubor do media/avatars
    filename = f"{uuid.uuid4().hex}.webp"
    filepath = AVATARS_DIR / filename
    image.save(filepath, format="WEBP", quality=85)

    service = UserService(session)
    user = await service.update_avatar(current_user_id, f"/backend/media/avatars/{filename}")
    return user

@router.patch("/users/change_password", summary="Zmena hesla")
async def change_password(schema: ChangePasswordSchema, session: AsyncSession = Depends(get_session),
                          current_user: UUID = Depends(get_current_user)):
    service = UserService(session)
    await service.change_password(user_id=current_user,
                                  old_password=schema.old_password,
                                  new_password=schema.new_password,
                                  confirm_password=schema.confirm_password)
    return (
        {"success": True},
    )
@router.get("/leaderboard", summary="Ziskani leaderboardu")
async def get_leaderboard(session: AsyncSession = Depends(get_session), current_user: UUID= Depends(get_current_user)):
    service = UserService(session)
    leaderboard = await service.get_leaderboard(current_user)
    return leaderboard

@router.get("/games",response_model=PaginatedGamesResponse, summary="Ziskani her uzivatele")
async def get_user_games(session: AsyncSession = Depends(get_session),
                         current_user: UUID = Depends(get_current_user),
                         limit: Annotated[int, Query(ge=1, le=100, description="Pocet her na stranku")] = 20,
                         offset: Annotated[int, Query(ge=0, description="Posun od zacatku")] = 0):
    service = GameService(session)
    return await service.get_user_games(current_user, limit=limit, offset=offset)