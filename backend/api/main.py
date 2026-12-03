import asyncio
import datetime

from fastapi import FastAPI, APIRouter
from fastapi.staticfiles import StaticFiles

from pathlib import Path as path

from backend.core.utils import cleanup_stale_games
from backend.db.session import connect_db, close_db
from backend.api.routers.user import router as user_router
from backend.api.routers.game import router as game_router
from backend.api.routers.friends import router as friends_router

# zivotni cyklus API. Pri zapnuti pripojime DB, pri vypnuti odpojime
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

app = FastAPI(lifespan=lifespan,
              description="""
                  # Chess Platform API

                  Backend API pro online sachovou platformu.

                  Aplikace umoznuje uzivatelum vytvaret herni mistnosti,
                  pripojovat se do her, hrat sachove partie a komunikovat
                  s ostatnimi hraci.

                  ## Hlavni funkce

                  - **Authentication** – registrace, prihlaseni a odhlaseni uzivatelu.
                  - **User profiles** – sprava uzivatelskych profilu a avataru.
                  - **Games** – vytvareni her, pripojovani hracu a sprava hernich mistnosti.
                  - **Chess gameplay** – provadeni a validace sachovych tahu.
                  - **Draw offers** – nabizeni, prijimani a odmitani remizy.
                  - **Leaderboard** – zebricek hracu a jejich herni statistiky.

                  ## Authentication

                  Autentizace uzivatelu probiha pomoci session cookie `session_id`.

                  Chranene endpointy vyzaduji platnou prihlasovaci session.

                  ## General information

                  - Format komunikace: JSON
                  - Protocol: HTTP / HTTPS
                  - API documentation: OpenAPI / Swagger UI
                  """,
              version="1.0.0",
              contact={
                  "name": "Gyarab.cz",
              },
              docs_url="/docs",
              redoc_url="/redoc",
              openapi_url="/openapi.json",)

api_router = APIRouter(prefix="/api/v1")

MEDIA_DIR = path("backend/media/avatars")
MEDIA_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/backend/media", StaticFiles(directory="backend/media"), name="media")

# pripojeni routeru
api_router.include_router(user_router)
api_router.include_router(game_router)
api_router.include_router(friends_router)
app.include_router(api_router)