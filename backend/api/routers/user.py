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
    summary="Zahájení registrace uživatele",
    description="""
    Zahájí registraci nového uživatele a odešle ověřovací kód
    na zadanou e-mailovou adresu.

    Průběh registrace:
    - Přijme e-mail, heslo a uživatelské jméno.
    - Ověří, zda již e-mailová adresa není registrována.
    - Vygeneruje šestimístný ověřovací kód.
    - Zahashuje heslo a uloží registrační údaje do Redis.
    - Odešle ověřovací kód na e-mail uživatele.

    Ověřovací kód je platný 10 minut.

    Po obdržení kódu musí uživatel pokračovat na endpoint
    /users/registration/verify.

    Možné chyby:
    - 409 Conflict – e-mailová adresa je již registrována.
    """,
    responses={
        409: {"description": "E-mailová adresa je již registrována."},
    },
    status_code=200,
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
    summary="Dokončení registrace pomocí ověřovacího kódu",
    description="""
    Dokončí registraci uživatele pomocí ověřovacího kódu
    zaslaného na jeho e-mailovou adresu.

    Průběh ověření:
    - Ověří existenci dočasných registračních údajů v Redis.
    - Zkontroluje správnost a platnost ověřovacího kódu.
    - Po úspěšném ověření vytvoří uživatele v databázi.
    - Odstraní dočasné registrační údaje z Redis.
    - Vytvoří přihlašovací session uživatele.
    - Uloží identifikátor session do HTTP cookie session_id.

    Platnost kódu je 10 minut.
    Uživatel má maximálně 5 neúspěšných pokusů.
    Po překročení limitu musí registraci zahájit znovu.

    Možné chyby:
    - 400 Bad Request – neplatný nebo expirovaný kód.
    - 429 Too Many Requests – překročen maximální počet pokusů.
    """,
    responses={
        400: {"description": "Neplatný nebo expirovaný ověřovací kód."},
        429: {"description": "Překročen maximální počet pokusů o ověření."},
    },
    status_code=200,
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

@router.post(
    "/auth/login",
    summary="Přihlášení uživatele",
    description="""
    Přihlásí existujícího uživatele do aplikace pomocí e-mailové adresy
    a hesla.

    Průběh přihlášení:
    - Vyhledá uživatele podle e-mailové adresy.
    - Ověří správnost zadaného hesla.
    - Vytvoří novou přihlašovací session.
    - Uloží session do Redis.
    - Předá identifikátor session klientovi prostřednictvím HTTP cookie.

    Cookie session_id je nastavena jako HttpOnly a SameSite=Lax.

    Pokud požadavek obsahuje předchozí session cookie,
    odpovídající session v Redis je před vytvořením nové odstraněna.

    Možné chyby:
    - 401 Unauthorized – nesprávná e-mailová adresa nebo heslo.
    """,
    responses={
        401: {"description": "Nesprávná e-mailová adresa nebo heslo."},
    },
    status_code=200,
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
    summary="Odhlášení uživatele",
    description="""
    Odhlásí aktuálně přihlášeného uživatele a ukončí jeho session.

    Průběh odhlášení:
    - Získá identifikátor session z HTTP cookie session_id.
    - Odstraní odpovídající session z Redis.
    - Odstraní cookie session_id z prohlížeče.

    Po úspěšném odhlášení již nelze původní session použít
    k autentizaci uživatele.

    Možné chyby:
    - 401 Unauthorized – požadavek neobsahuje session cookie.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
    },
    status_code=200,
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
async def user_logout(response: Response, session_id=Cookie(None)):
    if session_id is None:
        raise HTTPException(status_code=401, detail="User not authorized")

    response.delete_cookie(key="session_id")

    await storage.delete(f"session_id:{session_id}")

    return {"success": True}


@router.get(
    "/current_user",
    response_model=UserResponseSchema,
    summary="Získání informací o aktuálním uživateli",
    description="""
    Vrátí informace o aktuálně přihlášeném uživateli.

    Identita uživatele je ověřena pomocí závislosti get_current_user.

    Odpověď obsahuje:
    - UUID uživatele.
    - Uživatelské jméno.
    - E-mailovou adresu.
    - URL profilového obrázku.
    - ELO hodnocení.
    - Počet výher, proher a remíz.

    Endpoint vyžaduje platnou přihlašovací session.

    Možné chyby:
    - 401 Unauthorized – uživatel není přihlášen nebo nemá platnou session.
    - 404 Not Found – uživatel nebyl nalezen.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        404: {"description": "Uživatel nebyl nalezen."},
    },
    status_code=200,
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
    summary="Získání veřejného profilu uživatele",
    description="""
    Vrátí veřejně dostupné informace o uživateli podle jeho UUID.

    Endpoint umožňuje zobrazit profil libovolného uživatele
    bez nutnosti přihlášení.

    Parametry:
    - user_id – UUID identifikátor hledaného uživatele.

    Odpověď obsahuje informace definované v UserResponseSchema.

    Možné chyby:
    - 404 Not Found – uživatel nebyl nalezen.
    """,
    responses={
        404: {"description": "Uživatel nebyl nalezen."},
    },
    status_code=200,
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
    summary="Změna uživatelského jména",
    description="""
    Změní uživatelské jméno aktuálně přihlášeného uživatele.

    Průběh změny:
    - Přijme nové uživatelské jméno.
    - Identifikuje uživatele pomocí přihlašovací session.
    - Ověří existenci uživatele v databázi.
    - Aktualizuje uživatelské jméno.
    - Potvrdí změny v databázi.

    Omezení:
    - Změnu může provést pouze přihlášený uživatel.
    - Uživatel může změnit pouze své vlastní jméno.
    - Nové jméno musí obsahovat 3 až 50 znaků.

    Možné chyby:
    - 401 Unauthorized – uživatel není přihlášen.
    - 404 Not Found – uživatel nebyl nalezen.
    - 422 Unprocessable Entity – neplatné uživatelské jméno.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        404: {"description": "Uživatel nebyl nalezen."},
        422: {"description": "Neplatné uživatelské jméno."},
    },
    status_code=200,
)
async def change_name(
    new_name: ChangeNameSchema,
    session: AsyncSession = Depends(get_session),
    current_user: UUID = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
):
    await service.change_username(current_user, new_name.name)
    return {"success": True}


@router.post(
    "/avatar",
    response_model=UserResponseSchema,
    summary="Nahrání nebo změna profilového obrázku",
    description="""
    Nahraje nový profilový obrázek aktuálně přihlášeného uživatele
    nebo nahradí jeho stávající obrázek.

    Průběh zpracování:
    1. Přijme obrazový soubor ve formátu multipart/form-data.
    2. Zkontroluje maximální velikost souboru 5 MB.
    3. Ověří platnost obrázku pomocí knihovny Pillow.
    4. Převede obrázek do barevného prostoru RGB.
    5. Zmenší obrázek na maximální rozměry 256 × 256 px.
    6. Převede obrázek do formátu WEBP.
    7. Uloží obrázek do adresáře backend/media/avatars.
    8. Aktualizuje avatar_url uživatele v databázi.
    9. Po úspěšné aktualizaci odstraní předchozí obrázek,
       pokud existuje.

    Omezení:
    - Maximální velikost nahrávaného souboru je 5 MB.
    - Výsledný obrázek je uložen ve formátu WEBP.
    - Maximální rozměry jsou 256 × 256 px.
    - Nahrávání vyžaduje přihlášení.

    Možné chyby:
    - 400 Bad Request – neplatný obrazový soubor.
    - 401 Unauthorized – uživatel není přihlášen.
    - 404 Not Found – uživatel nebyl nalezen.
    - 413 Payload Too Large – soubor překročil 5 MB.
    - 422 Unprocessable Entity – nebyl předán požadovaný soubor.
    """,
    responses={
        400: {"description": "Nahraný soubor není platným obrázkem."},
        401: {"description": "Uživatel není přihlášen."},
        404: {"description": "Uživatel nebyl nalezen."},
        413: {"description": "Soubor překročil maximální velikost 5 MB."},
        422: {"description": "Nebyl předán požadovaný obrazový soubor."},
    },
    status_code=200,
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
    summary="Změna hesla uživatele",
    description="""
    Změní heslo aktuálně přihlášeného uživatele.

    Požadované údaje:
    - old_password – současné heslo.
    - new_password – nové heslo.
    - confirm_password – potvrzení nového hesla.

    Průběh změny:
    1. Ověří existenci uživatele v databázi.
    2. Zkontroluje správnost současného hesla.
    3. Ověří shodu nového hesla a jeho potvrzení.
    4. Zahashuje nové heslo.
    5. Aktualizuje hash hesla v databázi.
    6. Potvrdí změny v databázi.

    Nové heslo musí obsahovat minimálně 5 znaků.

    Možné chyby:
    - 400 Bad Request – nová hesla se neshodují.
    - 401 Unauthorized – současné heslo není správné.
    - 404 Not Found – uživatel nebyl nalezen.
    - 422 Unprocessable Entity – neplatné vstupní údaje.
    """,
    responses={
        400: {"description": "Nová hesla se neshodují."},
        401: {"description": "Současné heslo není správné."},
        404: {"description": "Uživatel nebyl nalezen."},
        422: {"description": "Neplatné vstupní údaje."},
    },
    status_code=200,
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
    summary="Získání globálního žebříčku uživatelů",
    description="""
    Vrátí aktuální žebříček uživatelů podle jejich herního výkonu.

    Žebříček využívá herní statistiky a ELO hodnocení uživatelů.

    Odpověď obsahuje:
    - Seznam uživatelů v žebříčku.
    - Herní statistiky jednotlivých uživatelů.
    - ELO hodnocení.
    - Informace o aktuální pozici přihlášeného uživatele.

    Konkrétní struktura odpovědi je určena implementací metody
    UserRepository.get_leaderboard().

    Endpoint je dostupný pouze přihlášeným uživatelům.

    Možné chyby:
    - 401 Unauthorized – uživatel není přihlášen.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
    },
    status_code=200,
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
    summary="Získání historie her uživatele",
    description="""
    Vrátí stránkovaný seznam her, kterých se aktuálně přihlášený
    uživatel zúčastnil.

    Výsledky jsou získávány prostřednictvím GameService.get_user_games().

    Parametry stránkování:

    - limit – maximální počet her vrácených v jedné odpovědi.
      Povolený rozsah je 1 až 100. Výchozí hodnota je 20.
    - offset – počet záznamů přeskočených od začátku seznamu.
      Výchozí hodnota je 0.

    Příklady použití:

    - První stránka: /users/games?limit=20&offset=0
    - Druhá stránka: /users/games?limit=20&offset=20
    - Třetí stránka: /users/games?limit=20&offset=40

    Odpověď odpovídá schématu PaginatedGamesResponse.

    Endpoint vyžaduje platnou přihlašovací session.

    Možné chyby:
    - 401 Unauthorized – uživatel není přihlášen.
    - 422 Unprocessable Entity – neplatná hodnota limit nebo offset.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        422: {"description": "Neplatné parametry stránkování."},
    },
    status_code=200,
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
