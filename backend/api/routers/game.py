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


@router.post(
    "/create",
    response_model=GameResponse,
    summary="Vytvoření nové herní místnosti",
    description="""
    Vytvoří novou šachovou hru pro aktuálně přihlášeného uživatele.

    Endpoint podporuje dva režimy vytváření her:

    **1. Veřejná hra**
    - Pokud není zadán parametr `opponent_id`, vytvoří se veřejná herní místnost.
    - Hra se uloží ve stavu `waiting`.
    - Do místnosti se může připojit libovolný jiný uživatel.
    - Hra začne po připojení druhého hráče.

    **2. Soukromá hra prostřednictvím pozvánky**
    - Pokud je zadán parametr `opponent_id`, vytvoří se soukromá herní místnost.
    - Parametr musí obsahovat UUID uživatele, kterého chce aktuální
      uživatel vyzvat ke hře.
    - Pozvat lze pouze uživatele, který je v seznamu přátel
      aktuálně přihlášeného uživatele.
    - Po vytvoření hry je automaticky vygenerována pozvánka
      a uložena do Redis.
    - Pozvaný uživatel může pozvánku přijmout prostřednictvím
      endpointu `/invite/accept/{invite_id}`.
    - Po přijetí pozvánky je druhý hráč přidán do herní místnosti
      a hra může začít.
    - Pokud pozvánka není přijata, hra a pozvánka jsou po
      5 minutách automaticky odstraněny.
    - Do soukromé hry se nemohou připojit ostatní uživatelé
      prostřednictvím běžného endpointu pro připojení do hry.

    **Parametry požadavku (GameCreateSchema):**
    - `opponent_id` – UUID přítele, kterého chce uživatel vyzvat.
      Pokud není zadán, vytvoří se veřejná hra.
    - `color` – požadovaná barva figur tvůrce hry (`white`, `black`, `random`).
    - `time_control` – časová kontrola ve formátu sekundy+increment
      (např. `600+0`, `180+2`).
    - `is_rated` – určuje, zda se jedná o hodnocenou partii.

    **Podmínky:**
    - Uživatel musí být přihlášen.
    - Uživatel musí existovat v databázi.
    - Uživatel nemůže vyzvat sám sebe.
    - Při vytváření soukromé hry musí být soupeř v seznamu přátel.

    **Možné chyby:**
    - 400 Bad Request – uživatel nemůže vyzvat sám sebe.
    - 401 Unauthorized – uživatel není přihlášen.
    - 403 Forbidden – vybraný soupeř není v seznamu přátel.
    - 404 Not Found – aktuální uživatel nebo vybraný soupeř nebyl nalezen.

    Odpověď obsahuje informace o vytvořené herní místnosti
    podle schématu GameResponse.
    """,
    responses={
        400: {"description": "Uživatel nemůže vyzvat sám sebe."},
        401: {"description": "Uživatel není přihlášen."},
        403: {"description": "Vybraný soupeř není v seznamu přátel."},
        404: {"description": "Uživatel nebyl nalezen."},
    },
    status_code=200,
)
async def create_game(
        payload: GameCreateSchema = GameCreateSchema(),
        service: GameService = Depends(get_game_service),
        current_user: uuid.UUID = Depends(get_current_user),
):
    game = await service.create_game(current_user, payload)
    return game


@router.get(
    "/open",
    response_model=PaginatedGamesResponse,
    summary="Získání seznamu otevřených her",
    description="""
    Vrátí stránkovaný seznam veřejných her, do kterých se mohou
    připojit další uživatelé.

    Seznam je získáván prostřednictvím metody
    `GameService.get_open_games()`.

    **Parametry stránkování:**
    - `limit` – maximální počet her vrácených v jedné odpovědi.
      Povolený rozsah je 1 až 100. Výchozí hodnota je 20.
    - `offset` – počet záznamů přeskočených od začátku seznamu.
      Výchozí hodnota je 0.

    **Struktura odpovědi:**
    - `items` – seznam dostupných her.
    - `total` – celkový počet odpovídajících her.
    - `limit` – maximální počet her na stránce.
    - `offset` – aktuální posun v seznamu.

    Endpoint je veřejně dostupný a nevyžaduje autentizaci.

    **Možné chyby:**
    - 422 Unprocessable Entity – neplatné parametry stránkování.
    """,
    responses={
        422: {"description": "Neplatné parametry stránkování."},
    },
    status_code=200,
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
    summary="Získání detailu hry",
    description="""
    Vrátí detailní informace o konkrétní hře podle jejího UUID.

    **Parametry:**
    - `game_id` – jednoznačný UUID identifikátor požadované hry.

    **Vrácené informace:**
    - Identifikátor hry.
    - Identifikátory obou hráčů.
    - Identifikátor vítěze.
    - Aktuální pozice šachové partie ve formátu FEN.
    - Záznam provedených tahů ve formátu PGN.
    - Aktuální stav hry a její výsledek.
    - Informace o nabídce remízy.
    - ELO hodnocení hráčů a jeho změny.
    - Časová kontrola a zbývající čas hráčů.
    - Časové údaje o vytvoření, zahájení a ukončení hry.

    Endpoint je veřejně dostupný a nevyžaduje autentizaci.

    **Možné chyby:**
    - 404 Not Found – hra s uvedeným UUID nebyla nalezena.
    """,
    responses={
        404: {"description": "Hra nebyla nalezena."},
    },
    status_code=200,
)
async def get_game(
    game_id: uuid.UUID,
    service: GameService = Depends(get_game_service),
):
    game = await service.get_game_by_id(game_id)
    return game


@router.patch(
    "/{game_id}/join",
    summary="Připojení uživatele do hry",
    description="""
    Připojí aktuálně přihlášeného uživatele do existující veřejné hry.

    **Průběh připojení:**
    - Vyhledá hru podle jejího UUID.
    - Ověří, zda hra existuje.
    - Zkontroluje, zda uživatel již není účastníkem hry.
    - Ověří, zda je hra stále ve stavu `waiting`.
    - Přiřadí uživatele k volné hráčské pozici.
    - Uloží změny do databáze.

    **Podmínky připojení:**
    - Uživatel musí být přihlášen.
    - Hra musí existovat.
    - Uživatel nesmí být již účastníkem hry.
    - Hra musí být ve stavu `waiting`.

    Barva figur uživatele je určena podle dostupné hráčské pozice.

    **Možné chyby:**
    - 401 Unauthorized – uživatel není přihlášen.
    - 404 Not Found – hra nebyla nalezena.
    - 405 Method Not Allowed – hra již byla zahájena nebo ukončena.
    - 409 Conflict – uživatel je již účastníkem hry.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        404: {"description": "Hra nebyla nalezena."},
        405: {"description": "Hra již byla zahájena nebo ukončena."},
        409: {"description": "Uživatel je již účastníkem hry."},
    },
    status_code=200,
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
    summary="Přijetí pozvánky do hry",
    description="""
    Přijme pozvánku do soukromé hry a připojí aktuálně přihlášeného
    uživatele do příslušné herní místnosti.

    **Průběh přijetí pozvánky:**
    - Vyhledá pozvánku v Redis podle jejího UUID.
    - Ověří, zda je pozvánka určena aktuálně přihlášenému uživateli.
    - Vyhledá odpovídající herní místnost.
    - Ověří, zda je hra stále ve stavu `waiting`.
    - Připojí uživatele na volnou hráčskou pozici.
    - Uloží změny do databáze.
    - Odstraní přijatou pozvánku z Redis.

    Pozvánka je uložena v Redis s platností 200 sekund.

    **Možné chyby:**
    - 403 Forbidden – pozvánka není určena aktuálnímu uživateli.
    - 404 Not Found – pozvánka nebo odpovídající hra nebyla nalezena.
    - 405 Method Not Allowed – hra již byla zahájena nebo ukončena.
    """,
    responses={
        403: {"description": "Pozvánka není určena aktuálnímu uživateli."},
        404: {"description": "Pozvánka nebo hra nebyla nalezena."},
        405: {"description": "Hra již byla zahájena nebo ukončena."},
    },
    status_code=200,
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
    summary="Odmítnutí pozvánky do hry",
    description="""
    Endpoint je určen k odmítnutí pozvánky do soukromé hry.

    Aktuální implementace zatím není dokončena.

    Po dokončení by měl endpoint:
    - Ověřit existenci pozvánky.
    - Ověřit, zda je pozvánka určena aktuálně přihlášenému uživateli.
    - Odstranit nebo označit pozvánku jako odmítnutou.
    - Vrátit potvrzení o provedení operace.

    **Poznámka:** V současné implementaci endpoint neprovádí
    žádnou operaci a vrací hodnotu `None`.
    """,
    status_code=200,
)
async def decline_invite(
    invite_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
    # Implementace bude doplněna později.
    pass

@router.post(
    "/{game_id}/resign",
    summary="Vzdání se v rozehrané hře",
    description="""
    Umožní aktuálně přihlášenému hráči vzdát se rozehrané partie.

    **Průběh operace:**
    - Ověří existenci herní místnosti.
    - Ověří, zda jsou v partii přítomni oba hráči.
    - Zkontroluje, zda je aktuálně přihlášený uživatel účastníkem hry.
    - Ověří, zda je hra ve stavu `playing`.
    - Nastaví vítěze na soupeře hráče, který se vzdal.
    - Aktualizuje herní statistiky obou hráčů.
    - Uloží změny do databáze.

    **Podmínky:**
    - Uživatel musí být přihlášen.
    - Uživatel musí být účastníkem dané hry.
    - Hra musí obsahovat oba hráče.
    - Hra musí být právě rozehraná.

    Po úspěšném provedení je hra ukončena vítězstvím soupeře
    na základě vzdání se.

    **Možné chyby:**
    - 401 Unauthorized – uživatel není přihlášen.
    - 403 Forbidden – uživatel není účastníkem hry.
    - 404 Not Found – hra nebo některý z hráčů nebyl nalezen.
    - 405 Method Not Allowed – hra není rozehraná nebo již byla ukončena.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        403: {"description": "Uživatel není účastníkem hry."},
        404: {"description": "Hra nebo některý z hráčů nebyl nalezen."},
        405: {"description": "Hra není rozehraná nebo již byla ukončena."},
    },
    status_code=200,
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
    summary="Odeslání nabídky remízy",
    description="""
    Umožní aktuálně přihlášenému hráči nabídnout soupeři ukončení
    rozehrané partie remízou.

    **Průběh operace:**
    - Ověří existenci hry a účast uživatele v ní prostřednictvím
      závislosti `get_user_game`.
    - Zkontroluje, zda je hra ve stavu `playing`.
    - Ověří, zda již v partii existuje aktivní nabídka remízy.
    - Pokud uživatel již vlastní nabídku odeslal, vrátí chybu.
    - Pokud nabídku odeslal soupeř, aktuální nabídka je přijata
      a hra je ukončena remízou.
    - Pokud žádná nabídka neexistuje, vytvoří novou nabídku remízy.
    - Uloží změny do databáze.

    **Podmínky:**
    - Uživatel musí být přihlášen.
    - Uživatel musí být účastníkem hry.
    - Hra musí být ve stavu `playing`.
    - Uživatel nesmí mít již vlastní aktivní nabídku remízy.

    **Možné chyby:**
    - 401 Unauthorized – uživatel není přihlášen.
    - 403 Forbidden – uživatel není účastníkem hry.
    - 404 Not Found – hra nebyla nalezena.
    - 405 Method Not Allowed – hra není rozehraná nebo již byla ukončena.
    - 409 Conflict – uživatel již odeslal vlastní nabídku remízy.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        403: {"description": "Uživatel není účastníkem hry."},
        404: {"description": "Hra nebyla nalezena."},
        405: {"description": "Hra není rozehraná nebo již byla ukončena."},
        409: {"description": "Uživatel již odeslal vlastní nabídku remízy."},
    },
    status_code=200,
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
    summary="Přijetí nabídky remízy",
    description="""
    Přijme aktivní nabídku remízy od soupeře a ukončí rozehranou
    partii nerozhodným výsledkem.

    **Průběh operace:**
    - Ověří existenci hry a účast uživatele v ní prostřednictvím
      závislosti `get_user_game`.
    - Zkontroluje, zda je hra ve stavu `playing`.
    - Ověří existenci aktivní nabídky remízy.
    - Zkontroluje, zda nabídku odeslal soupeř, nikoliv aktuální uživatel.
    - Aktualizuje statistiky obou hráčů.
    - Nastaví výsledek hry na remízu.
    - Uloží změny do databáze.

    **Podmínky:**
    - Uživatel musí být přihlášen.
    - Uživatel musí být účastníkem hry.
    - Hra musí být rozehraná.
    - V partii musí existovat aktivní nabídka remízy.
    - Uživatel nesmí přijímat vlastní nabídku.

    Po úspěšném přijetí nabídky je hra ukončena remízou.
    Oběma hráčům se zvýší počet remíz a ELO hodnocení se nezmění.

    **Možné chyby:**
    - 401 Unauthorized – uživatel není přihlášen.
    - 403 Forbidden – uživatel není účastníkem hry nebo se pokouší
      přijmout vlastní nabídku.
    - 404 Not Found – hra nebo některý z hráčů nebyl nalezen.
    - 405 Method Not Allowed – hra není rozehraná nebo nebyla odeslána
      žádná nabídka remízy.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        403: {"description": "Uživatel není oprávněn přijmout nabídku remízy."},
        404: {"description": "Hra nebo některý z hráčů nebyl nalezen."},
        405: {"description": "Hra není rozehraná nebo neexistuje aktivní nabídka remízy."},
    },
    status_code=200,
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
    summary="Odmítnutí nabídky remízy",
    description="""
    Odmítne aktivní nabídku remízy od soupeře a umožní pokračování
    rozehrané partie.

    **Průběh operace:**
    - Ověří existenci hry a účast uživatele v ní prostřednictvím
      závislosti `get_user_game`.
    - Zkontroluje, zda je hra ve stavu `playing`.
    - Ověří existenci aktivní nabídky remízy.
    - Zkontroluje, zda nabídku odeslal soupeř.
    - Odstraní aktivní nabídku remízy.
    - Uloží změny do databáze.

    **Podmínky:**
    - Uživatel musí být přihlášen.
    - Uživatel musí být účastníkem hry.
    - Hra musí být rozehraná.
    - V partii musí existovat aktivní nabídka remízy.
    - Uživatel může odmítnout pouze nabídku soupeře.

    Po odmítnutí nabídky hra pokračuje bez změny výsledku.

    **Možné chyby:**
    - 401 Unauthorized – uživatel není přihlášen.
    - 403 Forbidden – uživatel není oprávněn odmítnout vlastní nabídku.
    - 404 Not Found – hra nebyla nalezena.
    - 405 Method Not Allowed – hra není rozehraná nebo neexistuje
      aktivní nabídka remízy.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        403: {"description": "Uživatel nemůže odmítnout vlastní nabídku remízy."},
        404: {"description": "Hra nebyla nalezena."},
        405: {"description": "Hra není rozehraná nebo nebyla nabídnuta remíza."},
    },
    status_code=200,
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
    summary="Zrušení vlastní nabídky remízy",
    description="""
    Umožní aktuálně přihlášenému hráči zrušit vlastní aktivní nabídku remízy.

    **Průběh operace:**
    - Ověří existenci hry a účast uživatele v ní prostřednictvím
      závislosti `get_user_game`.
    - Zkontroluje, zda je hra ve stavu `playing`.
    - Ověří existenci aktivní nabídky remízy.
    - Zkontroluje, zda nabídku odeslal aktuální uživatel.
    - Odstraní aktivní nabídku remízy.
    - Uloží změny do databáze.

    **Podmínky:**
    - Uživatel musí být přihlášen.
    - Uživatel musí být účastníkem hry.
    - Hra musí být rozehraná.
    - V partii musí existovat aktivní nabídka remízy.
    - Uživatel může zrušit pouze vlastní nabídku.

    Po úspěšném zrušení nabídka přestává být aktivní
    a hra může pokračovat.

    **Možné chyby:**
    - 401 Unauthorized – uživatel není přihlášen.
    - 403 Forbidden – uživatel se pokouší zrušit nabídku soupeře.
    - 404 Not Found – hra nebyla nalezena.
    - 405 Method Not Allowed – hra není rozehraná nebo neexistuje
      aktivní nabídka remízy.
    """,
    responses={
        401: {"description": "Uživatel není přihlášen."},
        403: {"description": "Uživatel nemůže zrušit nabídku soupeře."},
        404: {"description": "Hra nebyla nalezena."},
        405: {"description": "Hra není rozehraná nebo nebyla nabídnuta remíza."},
    },
    status_code=200,
)
async def draw_cancel(
    game: Game = Depends(get_user_game),
    current_user=Depends(get_current_user),
    service: GameService = Depends(get_game_service),
):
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