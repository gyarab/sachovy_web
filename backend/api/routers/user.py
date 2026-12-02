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
    description="""
    Zahajeni registrace noveho uzivatele.

    Endpoint prijima registracni udaje uzivatele a zahaji proces overeni e-mailove adresy.
    Overovaci kod je vygenerovan a odeslan na zadanou e-mailovou adresu.

    - Overovaci kod je platny 10 minut.
    - Kod je docasne ulozen v ulozisti Redis.
    - Po obdrzeni kodu musi uzivatel pokracovat na endpoint /registration/verify.
    - Pokud e-mailova adresa nebo uzivatelske jmeno jiz existuje, registrace neni zahajena.

    Uspesna odpoved obsahuje potvrzeni o odeslani overovaciho kodu.
    """,
    responses={409: {"description": "Email nebo jmeno uz existuje"}},
    status_code=200,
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
    description="""
    Dokonceni registrace noveho uzivatele pomoci overovaciho kodu zaslaneho na e-mail.

    Endpoint prijima overovaci kod a udaje potrebne k dokonceni registrace.

    - Kod musi byt platny a nesmi byt expirovany.
    - Platnost overovaciho kodu je 10 minut od jeho vygenerovani.
    - Po uspesnem overeni je uzivatel vytvoren v databazi.
    - Uzivateli je automaticky vytvorena prihlasovaci session.
    - Identifikator session_id je ulozen do HTTP cookie.

    Odpoved obsahuje informace o novem uzivateli podle UserResponseSchema.
    """,
    summary="Potvrzeni registrace kodem z e-mailu",
    responses={400: {"description": "Neplatny nebo expirovany kod"}},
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
        max_age=3600,
        httponly=True,
        samesite="lax",
    )
    return user

@router.post(
    "/auth/login",
    summary="Prihlaseni",
    description="""
    Prihlaseni existujiciho uzivatele do aplikace.

    Endpoint prijima prihlasovaci udaje (login a heslo) a overuje jejich spravnost.

    - Pri spravnych udajich je vytvorena nova uzivatelska session.
    - Identifikator session_id je ulozen do HTTP cookie.
    - Cookie je nastavena jako HttpOnly a SameSite=Lax.
    - Pri nespravnem loginu nebo hesle je vracena chyba 401 Unauthorized.

    Po uspesnem prihlaseni muze uzivatel pristupovat k endpointum vyzadujicim autentizaci.
    """,
    responses={401: {"description": "Nespravny login nebo heslo"}},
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
    summary="Odhlaseni",
    description="""
    Odhlaseni aktualne prihlaseneho uzivatele.

    Endpoint ukonci aktualni prihlasovaci session.

    - Identifikator session_id je ziskan z HTTP cookie.
    - Session je odstranena z uloziste Redis.
    - Cookie session_id je odstranena z prohlizece.
    - Pokud uzivatel nema platnou session cookie, endpoint vraci chybu 401 Unauthorized.

    Po uspesnem odhlaseni jiz nelze puvodni session pouzit k autentizaci.
    """,
    responses={401: {"description": "Uzivatel neni prihlaseny"}},
    status_code=200,
)
async def user_logout(response: Response, session_id=Cookie(None)):
    if session_id is None:
        raise HTTPException(status_code=401, detail="User not authorized")

    response.delete_cookie(key="session_id")

    await storage.delete(f"session_id:{session_id}")

    return {"success": True}

@router.get("/current_user",
            response_model=UserResponseSchema,
            summary="Ziskani informaci o uzivateli",
            description="""
            Ziskani informaci o aktualne prihlasenem uzivateli.

            Identita uzivatele je overena pomoci session_id ulozeneho v HTTP cookie.

            Endpoint vraci informace o vlastnim uzivatelskem uctu podle UserResponseSchema.

            Mozne chyby:
            - 401 Unauthorized – uzivatel neni prihlasen nebo nema platnou session.
            - 404 Not Found – uzivatel nebyl nalezen v databazi.
            """,
            responses={401: {"description": "Uzivatel neni prihlaseny"},
                       404: {"description": "Uzivatel nenalezen"}},
            status_code=200,)
async def me(session: AsyncSession = Depends(get_session),
                           current_user= Depends(get_current_user)):
    service = UserService(session)
    user = await service.get_user_by_id(current_user)
    return user

@router.get("/users/{user_id}",
            summary="Ziskani informaci o uzivateli",
            description="""
            Ziskani verejne dostupnych informaci o uzivateli podle jeho UUID.

            Endpoint umoznuje zobrazit profil libovolneho uzivatele bez nutnosti autentizace.

            - Parametr user_id predstavuje UUID hledaneho uzivatele.
            - Odpoved obsahuje informace definovane v UserResponseSchema.
            - Pokud uzivatel neexistuje, endpoint vraci chybu 404 Not Found.

            Endpoint lze vyuzit napr. pri zobrazovani profilu soupere nebo jineho hrace.
            """,
            responses={404: {"description": "Uzivatel nenalezen"}},
            response_model=UserResponseSchema,
            status_code=200,)
async def get_user(user_id: UUID, session: AsyncSession = Depends(get_session)):
    service = UserService(session)
    user = await service.get_user_by_id(user_id)
    return user

@router.patch("/users/change_name",
              summary="Uprava jmena uzivatele",
              description="""
              Zmena uzivatelskeho jmena aktualne prihlaseneho uzivatele.

              Endpoint prijima nove uzivatelske jmeno a provadi jeho aktualizaci v databazi.

              - Zmenu muze provest pouze prihlaseny uzivatel.
              - Uzivatel muze menit pouze sve vlastni jmeno.
              - Identita uzivatele je urcena pomoci session_id v HTTP cookie.
              - Pokud uzivatel neni nalezen, je vracena chyba 404 Not Found.

              Po uspesne zmene endpoint vraci potvrzeni o provedeni operace.
              """,
              responses={404: {"description": "Uzivatel nenalezen"},
                         401: {"description": "Uzivatel neni prihlaseny"}},
              status_code=200,)
async def change_name(new_name: ChangeNameSchema, session: AsyncSession = Depends(get_session),
                      current_user: UUID = Depends(get_current_user) ):
    service = UserService(session)
    await service.change_username(current_user, new_name.name)
    return {"success": True}

@router.post("/avatar",
             response_model=UserResponseSchema,
             description="""
             Nahrani nebo aktualizace profilove fotografie aktualne prihlaseneho uzivatele.

             Endpoint prijima obrazovy soubor ve formatu podporovanem knihovnou Pillow.

             Prubeh zpracovani:
             - Kontrola maximalni velikosti souboru (5 MB).
             - Overeni, zda je soubor platnym obrazovym souborem.
             - Prevedeni obrazku do barevneho prostoru RGB.
             - Zmenseni obrazku na maximalni rozmery 256 x 256 px.
             - Konverze a ulozeni obrazku ve formatu WEBP.
             - Aktualizace avatar_url v databazi uzivatele.

             Mozne chyby:
             - 400 Bad Request – soubor neni platnym obrazkem.
             - 401 Unauthorized – uzivatel neni prihlasen.
             - 404 Not Found – uzivatel nebyl nalezen.
             - 413 Payload Too Large – soubor prekrocil maximalni velikost 5 MB.

             Odpoved obsahuje aktualizovane informace o uzivateli podle UserResponseSchema.
             """,
             summary="Zmena fotky uzivatele",
             responses={401: {"description": "Uzivatel neni prihlaseny"},
                         404: {"description": "Uzivatel nenalezen"},
                         413: {"description": "Soubor je prilis velky"},
                        400: {"description": "Neplatny soubor"},
                        },
             status_code=200,)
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

@router.patch("/users/change_password",
              summary="Zmena hesla",
              description="""
              Zmena hesla aktualne prihlaseneho uzivatele.

              Endpoint prijima stare heslo, nove heslo a jeho potvrzeni.

              Podminky zmeny:
              - Uzivatel musi byt prihlasen.
              - Stare heslo musi odpovidat heslu ulozenemu v databazi.
              - Nove heslo a jeho potvrzeni se musi shodovat.
              - Nove heslo je pred ulozenim zabezpeceno pomoci hashovaci funkce.

              Po uspesne zmene je puvodni hash hesla nahrazen novym.

              Mozne chyby:
              - 400 Bad Request – nove heslo a jeho potvrzeni se neshoduji.
              - 401 Unauthorized – stare heslo neni spravne.
              - 404 Not Found – uzivatel nebyl nalezen.
              """,
              responses={401: {"description": "Nespravne stare heslo"},
                         404: {"description": "Uzivatel nenalezen"},
                         400: {"description": "Hesla se neshoduji"},
                         },
              status_code=200,)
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
@router.get("/leaderboard",
            summary="Ziskani leaderboardu",
            description="""
            Ziskani aktualniho zebricku uzivatelu.

            Endpoint vraci poradi uzivatelu podle jejich herniho vykonu a zaroven informaci o aktualni pozici prihlaseneho uzivatele.

            Data lze vyuzit pro zobrazeni globalniho zebricku v aplikaci.

            - Pristup je povolen pouze prihlasenym uzivatelum.
            - Odpoved obsahuje leaderboard a informace o pozici aktualniho uzivatele.
            """,
            responses={401: {"description": "Uzivatel neni prihlaseny"}},
            status_code=200,)
async def get_leaderboard(session: AsyncSession = Depends(get_session), current_user: UUID= Depends(get_current_user)):
    service = UserService(session)
    leaderboard = await service.get_leaderboard(current_user)
    return leaderboard

@router.get("/games",response_model=PaginatedGamesResponse,
            summary="Ziskani her uzivatele",
            description="""
            Ziskani historie her aktualne prihlaseneho uzivatele.

            Endpoint vraci strankovany seznam her, kterych se uzivatel zucastnil.

            Parametry:
            - limit – maximalni pocet her vracenych v jedne odpovedi (1–100, vychozi hodnota 20).
            - offset – pocet preskocenych zaznamu od zacatku seznamu (vychozi hodnota 0).

            Odpoved odpovida strukture PaginatedGamesResponse.

            Endpoint vyzaduje autentizaci uzivatele.
            """,
            responses={401: {"description": "Uzivatel neni prihlaseny"}},
            status_code=200,)
async def get_user_games(session: AsyncSession = Depends(get_session),
                         current_user: UUID = Depends(get_current_user),
                         limit: Annotated[int, Query(ge=1, le=100, description="Pocet her na stranku")] = 20,
                         offset: Annotated[int, Query(ge=0, description="Posun od zacatku")] = 0):
    service = GameService(session)
    return await service.get_user_games(current_user, limit=limit, offset=offset)