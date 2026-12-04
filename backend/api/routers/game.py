import uuid
from typing import Annotated

from fastapi import APIRouter
from fastapi.params import Cookie, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.dependencies import get_session, get_current_user, get_user_game, get_game_service
from backend.db.models import Game
from backend.docs.game import GameDocumentation
from backend.schemas.game import GameResponse, GameCreateSchema, PaginatedGamesResponse
from backend.services.game import GameService

router = APIRouter(prefix="/games", tags=["Games"])


@router.post(
    "/create",
    response_model=GameResponse,
    **GameDocumentation.game_create
)
async def create_game(
        payload: GameCreateSchema = GameCreateSchema(),
        service: GameService = Depends(get_game_service),
        current_user: uuid.UUID = Depends(get_current_user),
):
    game = await service.create_game(current_user, payload)
    return game

@router.delete("/remove/{game_id}", **GameDocumentation.remove_game)
async def remove_game(game: Game = Depends(get_user_game),
                      current_user: uuid.UUID = Depends(get_current_user),
                      service: GameService = Depends(get_game_service)):
    await service.remove_game(current_user, game)
    return {"Success": True}

@router.get(
    "/open",
    response_model=PaginatedGamesResponse,
    **GameDocumentation.open_games
)
async def get_open_games(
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
    service: GameService = Depends(get_game_service),
):
    return await service.get_open_games(
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{game_id}",
    response_model=GameResponse,
    **GameDocumentation.get_game
)
async def get_game(
    game_id: uuid.UUID,
    service: GameService = Depends(get_game_service),
):
    game = await service.get_game_by_id(game_id)
    return game


@router.patch(
    "/{game_id}/join",
    **GameDocumentation.join_game
)
async def join_game(
    game_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.join_game(game_id, current_user)
    return {"Success": True}


@router.patch(
    "/invite/accept/{invite_id}",
    response_model=GameResponse,
    **GameDocumentation.accept_invite
)
async def accept_invite(
    invite_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    game = await service.accept_invite(current_user, invite_id)
    return game


@router.delete(
    "/invite/decline/{invite_id}",
    **GameDocumentation.decline_invite
)
async def decline_invite(
    invite_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.decline_invite(current_user, invite_id)
    return {"Success": True}

@router.post(
    "/{game_id}/resign",
    **GameDocumentation.resign_game
)
async def resign_game(
    game: Game = Depends(get_user_game),
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.resign_game(game, current_user)
    return {"Success": True}


@router.patch(
    "/{game_id}/draw_offer",
    **GameDocumentation.draw_offer
)
async def draw_game(
    game: Game = Depends(get_user_game),
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.draw_offer(game, current_user)
    return {"Success": True}


@router.post(
    "/{game_id}/draw_accept",
    **GameDocumentation.draw_accept
)
async def draw_accept(
    game: Game = Depends(get_user_game),
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.draw_game(game, current_user)
    return {"Success": True}


@router.post(
    "/{game_id}/draw_decline",
    **GameDocumentation.draw_decline
)
async def draw_decline(
    game: Game = Depends(get_user_game),
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.draw_decline(game, current_user)
    return {"Success": True}


@router.patch(
    "/{game_id}/draw_cancel",
    **GameDocumentation.draw_cancel
)
async def draw_cancel(
    game: Game = Depends(get_user_game),
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    await service.draw_cancel(game, current_user)
    return {"Success": True}

@router.get("/rematch/{game_id}/invite", **GameDocumentation.rematch_invite)
async def rematch_invite(primary_game: Game = Depends(get_user_game),
                        current_user=Depends(get_current_user),
                        service: GameService = Depends(get_game_service)):
    await service.rematch_invite(primary_game, current_user)
    return {"Success": True}

@router.post("/rematch/{game_id}/accept", response_model=GameResponse, **GameDocumentation.rematch_accept)
async def rematch_accept(primary_game: Game = Depends(get_user_game),
                        current_user=Depends(get_current_user),
                         service: GameService = Depends(get_game_service)
):
    game = await service.rematch_accept(primary_game, current_user)
    return game

@router.delete("/rematch/{game_id}/decline", **GameDocumentation.rematch_decline)
async def rematch_decline(primary_game: Game = Depends(get_user_game),
                          current_user=Depends(get_current_user),
                          service: GameService = Depends(get_game_service)):
    await service.rematch_decline(primary_game, current_user)
    return {"Success": True}
@router.post("/{game_id}/move",
             summary="Prazdny endpoint pro tahy",
             description="""
             Endpoint urceny pro odesilani hernich tahu v konkretni hre.

             Slouzi jako vstupni bod pro komunikaci mezi frontendem a herni logikou.

             Aktualne je endpoint ve fazi pripravy a jeho funkcionalita bude doplnena o validaci a zpracovani tahu pomoci knihovny python-chess.

             Detailni struktura pozadavku, pravidla validace a format odpovedi budou specifikovany po implementaci herni logiky.
             """,
             status_code=200,)
async def move(game: Game = Depends(get_user_game),
               service: GameService = Depends(get_game_service)):
    """Tady Viktor napise svou logiku pomoci py-chess"""
    pass