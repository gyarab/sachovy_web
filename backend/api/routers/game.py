import uuid
from typing import Annotated

from fastapi import APIRouter
from fastapi.params import Cookie, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.dependencies import get_session, get_current_user, get_user_game, get_game_service
from backend.db.models import Game
from backend.schemas.game import GameResponse, GameCreateSchema, PaginatedGamesResponse
from backend.services.game import GameService

router = APIRouter(prefix="/games", tags=["Games"])

@router.post("/create",
             response_model=GameResponse,
             summary="vytvareni nove hry",
            description="""
            Vytvoreni nove herni mistnosti.
            
            Endpoint vytvori novou hru pro aktualne prihlaseneho uzivatele.
            
            - Vytvoreni hry vyzaduje autentizaci.
            - Udaje o nove hre jsou predavany pomoci GameCreateSchema.
            - Pokud nejsou zadany zadne parametry, pouziji se vychozi hodnoty schema.
            - Vytvorena hra je ulozena do databaze.
            - Odpoved obsahuje informace o vytvorene hre podle GameResponse.
            
            Uzivatel musi existovat v databazi.
            """,
             responses={401: {"description": "Uzivatel neni prihlaseny"},
                        404: {"description": "Uzivatel nenalezen"},},
             status_code=200,)
async def create_game(
    payload: GameCreateSchema = GameCreateSchema(),
    service: GameService = Depends(get_game_service),
    current_user: uuid.UUID = Depends(get_current_user),
):
    game = await service.create_game(current_user, payload)
    return game

@router.get("/open",
            response_model=PaginatedGamesResponse,
            summary="Ziskani otevrenych her",
            description="""
            Ziskani seznamu otevrenych her, do kterych se mohou zapojit dalsi uzivatele.
            
            Endpoint vraci strankovany seznam dostupnych her.
            
            Parametry:
            - limit – maximalni pocet her v jedne odpovedi (1–100, vychozi hodnota 20).
            - offset – pocet preskocenych zaznamu (vychozi hodnota 0).
            
            Odpoved odpovida strukture PaginatedGamesResponse.
            
            Endpoint je verejne dostupny a nevyzaduje autentizaci.
            """,
            responses={401: {"description": "Uzivatel neni prihlaseny"}},
            status_code=200,)
async def get_open_games(
    limit: Annotated[int, Query(ge=1, le=100, description="Pocet her na stranku")] = 20,
    offset: Annotated[int, Query(ge=0, description="Posun od zacatku")] = 0,
    service: GameService = Depends(get_game_service),
):
    return await service.get_open_games(limit=limit, offset=offset)
@router.get("/{game_id}",
            response_model=GameResponse,
            summary="Ziskani informaci o hre",
            description="""
            Ziskani detailnich informaci o konkretni hre podle jejiho UUID.
            
            Endpoint vraci informace o hre definovane strukturou GameResponse.
            
            Parametry:
            - game_id – UUID identifikator pozadovane hry.
            
            Endpoint nevyzaduje autentizaci.
            
            Pokud hra s uvedenym UUID neexistuje, je vracena chyba 404 Not Found.
            """,
            responses={404: {"description": "Hra nenalezena"}},
            status_code=200,)
async def get_game(game_id: uuid.UUID,
                    service: GameService = Depends(get_game_service)):
    game = await service.get_game_by_id(game_id)
    return game

@router.patch("/{game_id}/join",
              summary="Pridani uzivatele do hry",
              description="""
              Pripojeni aktualne prihlaseneho uzivatele do existujici herni mistnosti.

              Endpoint prida uzivatele mezi ucastniky vybrane hry.

              Podminky:
              - Uzivatel musi byt prihlasen.
              - Hra musi existovat.
              - Uzivatel nesmi byt jiz ucastnikem teto hry.
              - Hra musi byt ve stavu, ktery umoznuje pripojeni dalsich hracu.

              Mozne chyby:
              - 404 Not Found – hra nebyla nalezena.
              - 409 Conflict – uzivatel je jiz ucastnikem hry.
              - 405 Method Not Allowed – hra jiz byla zahajena nebo ukoncena.

              Po uspesnem pripojeni endpoint vraci potvrzeni o provedeni operace.
              """,
              responses={404: {"description": "Hra nenalezena"},
                          409: {"description": "Uzivatel uz je ve hre"},
                         405: {"description": "Hra uz se zacala nebo skoncila"}},
              status_code=200,)
async def join_game(game_id: uuid.UUID, current_user = Depends(get_current_user),
                    service: GameService = Depends(get_game_service)):
    await service.join_game(game_id, current_user)
    return {"Success": True}

@router.patch("/invite/accept/{invite_id}", response_model=GameResponse,)
async def accept_invite(invite_id: uuid.UUID,
                        current_user = Depends(get_current_user),
                        service: GameService = Depends(get_game_service)):
    game = await service.accept_invite(current_user, invite_id)
    return game

@router.delete("/invite/decline/{invite_id}")
async def decline_invite(invite_id: uuid.UUID,
                         current_user = Depends(get_current_user),
                         service: GameService = Depends(get_game_service)):
    # dodelam pozdeji
    pass

@router.post("/{game_id}/resign",
             summary="Vzdani se ze hry",
             description="""
             Vzdani se aktualne prihlaseneho uzivatele v konkretni hre.

             Endpoint umoznuje ucastnikovi hry dobrovolne ukoncit svou ucast vzdanim se.

             Podminky:
             - Uzivatel musi byt prihlasen.
             - Hra musi existovat.
             - Uzivatel musi byt ucastnikem dane hry.
             - Hra musi byt ve stavu, ve kterem je mozne se vzdat.

             Mozne chyby:
             - 403 Forbidden – uzivatel neni ucastnikem hry.
             - 404 Not Found – hra nebyla nalezena.
             - 405 Method Not Allowed – hra neni zahajena nebo jiz byla ukoncena.

             Po uspesnem provedeni je vzdani se zaznamenano v hernim stavu.
             """,
             responses={
                 404: {"description": "Hra nenalezena"},
                 405: {"description": "Hra neni zacata nebo uz je dokoncena"},
                 403: {"description": "Uzivatel neni clen hry"}
             },
             status_code=200,)
async def resign_game(game: Game = Depends(get_user_game), current_user = Depends(get_current_user),
                    service: GameService = Depends(get_game_service)):
    await service.resign_game(game, current_user)
    return {"Success": True}

@router.patch("/{game_id}/draw_offer",
              summary="nabidka remizy",
              description="""
              Odeslani nabidky remizy druhemu ucastnikovi hry.

              Endpoint umoznuje aktualne prihlasenemu hraci navrhnout ukonceni hry remizou.

              Podminky:
              - Uzivatel musi byt prihlasen a musi byt ucastnikem hry.
              - Hra musi byt zahajena a nesmi byt ukoncena.
              - Uzivatel nesmi mit jiz odeslanou aktivni nabidku remizy.

              Po odeslani nabidky muze druhy hrac nabidku prijmout nebo odmitnout.

              Mozne chyby:
              - 403 Forbidden – uzivatel neni ucastnikem hry.
              - 404 Not Found – hra nebyla nalezena.
              - 405 Method Not Allowed – hra neni zahajena nebo jiz byla ukoncena.
              - 409 Conflict – uzivatel jiz odeslal nabidku remizy.
              """,
              responses={404: {"description": "Hra nenalezena"},
                         409: {"description": "Uzivatel uz odesilal nabidku"},
                         405: {"description": "Hra neni zacata nebo uz je dokoncena"},
                         403: {"description": "Uzivatel neni clen hry"}},
              status_code=200,)
async def draw_game(game: Game = Depends(get_user_game), current_user = Depends(get_current_user),
                    service: GameService = Depends(get_game_service)):
    await service.draw_offer(game, current_user)
    return {"Success": True}

@router.post("/{game_id}/draw_accept",
             summary="potvrzeni nabidky remizy",
             description="""
             Prijeti nabidky remizy od druheho ucastnika hry.

             Endpoint umoznuje potvrdit existujici nabidku remizy a ukoncit hru nerozhodnym vysledkem.

             Podminky:
             - Uzivatel musi byt prihlasen a musi byt ucastnikem hry.
             - Hra musi byt ve stavu, ktery umoznuje prijeti remizy.
             - V dane hre musi existovat aktivni nabidka remizy.
             - Uzivatel musi byt opravnen nabidku prijmout.

             Po uspesnem prijeti nabidky je hra ukoncena remizou.

             Mozne chyby:
             - 403 Forbidden – uzivatel neni opravnen prijmout nabidku.
             - 404 Not Found – hra nebyla nalezena.
             - 405 Method Not Allowed – hra neni zahajena, jiz byla ukoncena nebo nebyla nabidnuta remiza.
             - 409 Conflict – uzivatel jiz odeslal nabidku remizy.
             """,
             responses={404: {"description": "Hra nenalezena"},
                         405: {"description": "Hra neni zacata nebo uz je dokoncena | Remiza nebyla nabidnuta"},
                         403: {"description": "Uzivatel neni clen hry | Uzivatel nemuze potvrdit nabidku"},
                        409: {"description": "Uzivatel uz odesilal nabidku"}},
             status_code=200,)
async def draw_accept(game: Game = Depends(get_user_game), current_user = Depends(get_current_user),
                    service: GameService = Depends(get_game_service)):
    await service.draw_game(game, current_user)
    return {"Success": True}

@router.post("/{game_id}/draw_decline",
             summary="odmienka nabidky remizy",
             description="""
             Odmitnuti nabidky remizy od druheho ucastnika hry.

             Endpoint umoznuje aktualne prihlasenemu hraci odmitnout aktivni nabidku remizy.

             Podminky:
             - Uzivatel musi byt prihlasen a musi byt ucastnikem hry.
             - Hra musi byt zahajena a nesmi byt ukoncena.
             - V dane hre musi existovat aktivni nabidka remizy.
             - Uzivatel muze odmitnout pouze nabidku, kterou sam neodeslal.

             Po odmitnuti nabidky hra pokracuje bez zmeny vysledku.

             Mozne chyby:
             - 403 Forbidden – uzivatel neni opravnen odmitnout vlastni nabidku.
             - 404 Not Found – hra nebyla nalezena.
             - 405 Method Not Allowed – hra neni zahajena, jiz byla ukoncena nebo nebyla nabidnuta remiza.
             """,
             responses={404: {"description": "Hra nenalezena"},
                         405: {"description": "Hra neni zacata nebo uz je dokoncena | Remiza nebyla nabidnuta"},
                         403: {"description": "Uzivatel neni clen hry | Uzivatel nemuze odmitnout svou nabidku"},},
             status_code=200,)
async def draw_decline(game: Game = Depends(get_user_game), current_user = Depends(get_current_user),
                    service: GameService = Depends(get_game_service)):
    await service.draw_decline(game, current_user)
    return {"Success": True}

@router.patch("/{game_id}/draw_cancel",
              summary="zruzeni nabidky remizy",
              description="""
              Zruseni vlastni aktivni nabidky remizy.

              Endpoint umoznuje hraci odvolat nabidku remizy, kterou predtim odeslal druhemu ucastnikovi hry.

              Podminky:
              - Uzivatel musi byt prihlasen a musi byt ucastnikem hry.
              - Hra musi byt zahajena a nesmi byt ukoncena.
              - V dane hre musi existovat aktivni nabidka remizy.
              - Uzivatel muze zrusit pouze vlastni nabidku.

              Po uspesnem zruseni nabidka prestava byt aktivni a hra muze pokracovat.

              Mozne chyby:
              - 403 Forbidden – uzivatel neni opravnen zrusit nabidku.
              - 404 Not Found – hra nebyla nalezena.
              - 405 Method Not Allowed – hra neni zahajena, jiz byla ukoncena nebo nebyla nabidnuta remiza.
              """,
              status_code=200,
              responses={404: {"description": "Hra nenalezena"},
                         405: {"description": "Hra neni zacata nebo uz je dokoncena | Remiza nebyla nabidnuta"},
                         403: {"description": "Uzivatel neni clen hry | Uzivatel nemuze zrusit cizi nabidku"},})
async def draw_cancel(game: Game = Depends(get_user_game), current_user = Depends(get_current_user),
                    service: GameService = Depends(get_game_service)):
    await service.draw_cancel(game, current_user)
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