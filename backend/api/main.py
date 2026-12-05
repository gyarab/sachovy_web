import asyncio

from fastapi import FastAPI, APIRouter
from fastapi.staticfiles import StaticFiles

from pathlib import Path as path

from starlette.middleware.cors import CORSMiddleware

from backend.config.config import config
from backend.core.utils import cleanup_stale_games
from backend.db.session import connect_db, close_db
from backend.api.routers.user import router as user_router
from backend.api.routers.game import router as game_router
from backend.api.routers.friends import router as friends_router
from backend.api.routers.chat import router as chat_router
from backend.api.routers.admin import router as admin_router

# Životní cyklus API.
# Při spuštění se připojí databáze a spustí úloha
# pro automatické čištění neaktivních her.
# Při vypnutí se úloha ukončí a databáze odpojí.

async def lifespan(app: FastAPI):
    await connect_db()

    cleanup_task = asyncio.create_task(cleanup_stale_games())

    yield

    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

    await close_db()


app = FastAPI(
    lifespan=lifespan,
    title="Chess Platform API",
    summary="Backend API pro online šachovou platformu.",
    description="""
# Chess Platform API

Backendové rozhraní online šachové platformy umožňující registraci
uživatelů, správu hráčských profilů, vytváření herních místností
a hraní šachových partií v reálném čase.

API poskytuje také funkce pro správu přátel, komunikaci mezi hráči
prostřednictvím herních pozvánek, evidenci herních výsledků
a zobrazování žebříčku hráčů.

## Hlavní funkce API

### 1. Uživatelské účty a autentizace
- Registrace nových uživatelů pomocí e-mailové adresy.
- Ověření e-mailové adresy prostřednictvím jednorázového kódu.
- Přihlášení a odhlášení uživatelů.
- Správa uživatelského jména a hesla.
- Zobrazení vlastního profilu a veřejných profilů ostatních hráčů.
- Nahrávání a aktualizace profilových fotografií.

### 2. Herní místnosti
- Vytváření nových herních místností.
- Výběr barvy šachových figur.
- Nastavení časové kontroly a herního režimu.
- Vytváření soukromých her pro konkrétního soupeře.
- Prohlížení dostupných herních místností.
- Připojování hráčů do existujících her.
- Přijímání herních pozvánek.

### 3. Správa šachových partií
- Evidence průběhu jednotlivých her.
- Ukládání aktuální pozice šachovnice ve formátu FEN.
- Uchovávání historie tahů ve formátu PGN.
- Evidence herního stavu a výsledku partie.
- Sledování zbývajícího času jednotlivých hráčů.
- Možnost vzdát probíhající partii.

### 4. Nabídky remízy
- Odesílání nabídky remízy soupeři.
- Přijetí nabídky a ukončení partie remízou.
- Odmítnutí nabídky remízy.
- Zrušení vlastní aktivní nabídky.

### 5. Přátelé a uživatelské vztahy
- Zobrazování seznamu přátel.
- Odesílání žádostí o přátelství.
- Zobrazování příchozích žádostí.
- Přijímání a odmítání žádostí.
- Odebírání uživatelů ze seznamu přátel.
- Blokování a odblokování uživatelů.

### 6. Statistiky a žebříček
- Zobrazování globálního žebříčku hráčů.
- Evidence počtu vítězství, proher a remíz.
- Sledování ELO hodnocení hráčů.
- Zobrazování historie odehraných partií.
- Stránkování seznamu her.

## Autentizace a zabezpečení

Autentizace uživatelů je založena na identifikátoru
`session_id`, který je ukládán do HTTP cookie.

- Přihlašovací session jsou uchovávány v úložišti Redis.
- Chráněné endpointy vyžadují platnou session.
- Cookie je při přihlášení nastavena jako `HttpOnly`
  a `SameSite=Lax`.
- Při odhlášení je session odstraněna z úložiště Redis.
- Registrace využívá ověření e-mailové adresy pomocí
  jednorázového kódu s omezenou platností.

## Technické informace

- **Backend framework:** FastAPI
- **Databáze:** SQL databáze prostřednictvím SQLAlchemy
- **Databázová komunikace:** Asynchronní přístup
- **Session storage:** Redis
- **Formát dat:** JSON
- **Komunikační protokol:** HTTP / HTTPS
- **Identifikátory:** UUID
- **Dokumentace:** OpenAPI, Swagger UI a ReDoc

## Verze API

Aktuální verze API: `v1`

Všechny aplikační endpointy jsou dostupné pod prefixem:

`/api/v1`

## Dokumentace

- **Swagger UI:** `/docs`
- **ReDoc:** `/redoc`
- **OpenAPI JSON:** `/openapi.json`

API je určeno pro komunikaci s klientskou aplikací
online šachové platformy.
""",
    version="1.0.0",
    contact={
        "name": "Gyarab.cz",
    },
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


api_router = APIRouter(prefix="/api/v1")

MEDIA_DIR = path("backend/media/avatars")
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/backend/media",
    StaticFiles(directory="backend/media"),
    name="media",
)

# Připojení jednotlivých routerů

api_router.include_router(user_router)
api_router.include_router(game_router)
api_router.include_router(friends_router)
api_router.include_router(chat_router)
api_router.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS.origins,
    allow_credentials=True,
    allow_methods=config.CORS.methods,
    allow_headers=config.CORS.headers,
)

app.include_router(api_router)

