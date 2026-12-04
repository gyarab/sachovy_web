class GameDocumentation:
    game_create = {
        "summary": "Vytvoření nové herní místnosti",
        "description": """
        Vytvoří novou šachovou hru pro aktuálně přihlášeného uživatele.

        Endpoint podporuje dva režimy vytváření her:

        **1. Veřejná hra**
        - Pokud není zadán parametr `opponent_id`, vytvoří se veřejná herní místnost.
        - Hra se uloží ve stavu `waiting`.
        - Do místnosti se může připojit libovolný jiný uživatel.
        - Hra začne po připojení druhého hráče.

        **2. Soukromá hra prostřednictvím pozvánky**
        - Pokud je zadán parametr `opponent_id`, vytvoří se soukromá herní místnost.
        - Pozvat lze pouze uživatele ze seznamu přátel.
        - Automaticky se vytvoří pozvánka uložená v Redis.
        - Pozvaný uživatel může pozvánku přijmout pomocí `/invite/accept/{invite_id}`.
        - Pokud pozvánka není přijata, hra a pozvánka jsou po 5 minutách odstraněny.
        - Do soukromé hry se nemohou připojit ostatní uživatelé běžným způsobem.

        **Parametry požadavku:**
        - `opponent_id` – UUID přítele, kterého chce uživatel vyzvat.
        - `color` – požadovaná barva figur (`white`, `black`, `random`).
        - `time_control` – časová kontrola, například `600+0` nebo `180+2`.
        - `is_rated` – určuje, zda se jedná o hodnocenou partii.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Uživatel musí existovat.
        - Uživatel nemůže vyzvat sám sebe.
        - Soupeř musí být v seznamu přátel.

        **Možné chyby:**
        - **400 Bad Request** – uživatel nemůže vyzvat sám sebe.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – soupeř není v seznamu přátel.
        - **404 Not Found** – uživatel nebyl nalezen.
        """,
        "responses": {
            400: {"description": "Uživatel nemůže vyzvat sám sebe."},
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Vybraný soupeř není v seznamu přátel."},
            404: {"description": "Uživatel nebyl nalezen."},
        },
    }

    open_games = {
        "summary": "Získání seznamu otevřených her",
        "description": """
        Vrátí stránkovaný seznam veřejných her, do kterých se mohou připojit další uživatelé.

        **Parametry stránkování:**
        - `limit` – maximální počet her na stránce (1–100), výchozí hodnota 20.
        - `offset` – počet přeskočených záznamů, výchozí hodnota 0.

        **Struktura odpovědi:**
        - `items` – seznam dostupných her.
        - `total` – celkový počet odpovídajících her.
        - `limit` – maximální počet her na stránce.
        - `offset` – aktuální posun v seznamu.

        Endpoint je veřejně dostupný a nevyžaduje autentizaci.

        **Možné chyby:**
        - **422 Unprocessable Entity** – neplatné parametry stránkování.
        """,
        "responses": {
            422: {"description": "Neplatné parametry stránkování."},
        },
    }

    get_game = {
        "summary": "Získání detailu hry",
        "description": """
        Vrátí detailní informace o konkrétní hře podle jejího UUID.

        **Parametry:**
        - `game_id` – UUID identifikátor požadované hry.

        **Vrácené informace:**
        - Identifikátor hry a obou hráčů.
        - Identifikátor vítěze.
        - Aktuální pozice partie ve formátu FEN.
        - Záznam provedených tahů ve formátu PGN.
        - Aktuální stav hry a její výsledek.
        - Informace o nabídce remízy.
        - ELO hodnocení hráčů a jeho změny.
        - Časová kontrola a zbývající čas hráčů.
        - Časové údaje o vytvoření, zahájení a ukončení hry.

        Endpoint je veřejně dostupný a nevyžaduje autentizaci.

        **Možné chyby:**
        - **404 Not Found** – hra nebyla nalezena.
        """,
        "responses": {
            404: {"description": "Hra nebyla nalezena."},
        },
    }

    join_game = {
        "summary": "Připojení uživatele do hry",
        "description": """
        Připojí aktuálně přihlášeného uživatele do existující veřejné hry.

        **Průběh operace:**
        - Vyhledá hru podle UUID.
        - Ověří její existenci a stav `waiting`.
        - Zkontroluje, zda uživatel již není účastníkem hry.
        - Přiřadí uživatele k volné hráčské pozici.
        - Uloží změny do databáze.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Hra musí existovat a být ve stavu `waiting`.
        - Uživatel nesmí být již účastníkem hry.

        Barva figur je určena podle dostupné hráčské pozice.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **404 Not Found** – hra nebyla nalezena.
        - **405 Method Not Allowed** – hra již byla zahájena nebo ukončena.
        - **409 Conflict** – uživatel je již účastníkem hry.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Hra nebyla nalezena."},
            405: {"description": "Hra již byla zahájena nebo ukončena."},
            409: {"description": "Uživatel je již účastníkem hry."},
        },
    }

    accept_invite = {
        "summary": "Přijetí pozvánky do hry",
        "description": """
        Přijme pozvánku do soukromé hry a připojí aktuálně přihlášeného uživatele.

        **Průběh operace:**
        - Vyhledá pozvánku v Redis podle UUID.
        - Ověří, zda je pozvánka určena aktuálnímu uživateli.
        - Vyhledá odpovídající herní místnost.
        - Ověří, zda je hra ve stavu `waiting`.
        - Připojí uživatele na volnou hráčskou pozici.
        - Uloží změny do databáze.
        - Odstraní přijatou pozvánku z Redis.

        Pozvánka je uložena v Redis s platností 200 sekund.

        **Možné chyby:**
        - **403 Forbidden** – pozvánka není určena aktuálnímu uživateli.
        - **404 Not Found** – pozvánka nebo hra nebyla nalezena.
        - **405 Method Not Allowed** – hra již byla zahájena nebo ukončena.
        """,
        "responses": {
            403: {"description": "Pozvánka není určena aktuálnímu uživateli."},
            404: {"description": "Pozvánka nebo hra nebyla nalezena."},
            405: {"description": "Hra již byla zahájena nebo ukončena."},
        },
    }

    decline_invite = {
        "summary": "Odmítnutí pozvánky do hry",
        "description": """
        Odmítne pozvánku do soukromé hry a odstraní odpovídající
        herní místnost.

        **Průběh operace:**
        - Vyhledá pozvánku v Redis podle jejího UUID.
        - Ověří, zda pozvánka existuje.
        - Zkontroluje, zda je pozvánka určena aktuálně přihlášenému uživateli.
        - Vyhledá odpovídající herní místnost podle jejího UUID.
        - Ověří existenci herní místnosti.
        - Odstraní herní místnost z databáze.
        - Potvrdí změny v databázi.
        - Odstraní pozvánku z Redis.

        **Parametry:**
        - `invite_id` – UUID identifikátor pozvánky, kterou chce uživatel odmítnout.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Pozvánka musí existovat v Redis.
        - Pozvánka musí být určena aktuálně přihlášenému uživateli.
        - Odpovídající herní místnost musí existovat.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – pozvánka není určena aktuálnímu uživateli.
        - **404 Not Found** – pozvánka nebo odpovídající herní místnost nebyla nalezena.

        Po úspěšném odmítnutí je herní místnost odstraněna z databáze
        a pozvánka je odstraněna z Redis.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Pozvánka není určena aktuálnímu uživateli."},
            404: {"description": "Pozvánka nebo herní místnost nebyla nalezena."},
        },
    }

    resign_game = {
        "summary": "Vzdání se v rozehrané hře",
        "description": """
        Umožní aktuálně přihlášenému hráči vzdát se rozehrané partie.

        **Průběh operace:**
        - Ověří existenci herní místnosti.
        - Ověří přítomnost obou hráčů.
        - Zkontroluje účast aktuálního uživatele.
        - Ověří stav hry `playing`.
        - Nastaví vítěze na soupeře hráče, který se vzdal.
        - Aktualizuje herní statistiky obou hráčů.
        - Uloží změny do databáze.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Uživatel musí být účastníkem hry.
        - Hra musí obsahovat oba hráče.
        - Hra musí být rozehraná.

        Po úspěšném provedení je hra ukončena vítězstvím soupeře.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není účastníkem hry.
        - **404 Not Found** – hra nebo některý z hráčů nebyl nalezen.
        - **405 Method Not Allowed** – hra není rozehraná nebo již byla ukončena.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel není účastníkem hry."},
            404: {"description": "Hra nebo některý z hráčů nebyl nalezen."},
            405: {"description": "Hra není rozehraná nebo již byla ukončena."},
        },
    }

    move_game = {
        "summary": "Odeslání herního tahu",
        "description": """
        Endpoint určený pro odesílání herních tahů v konkrétní šachové partii.

        Slouží jako vstupní bod pro komunikaci mezi frontendem a herní logikou.

        Aktuálně je endpoint ve fázi přípravy. Jeho funkcionalita bude
        doplněna o validaci a zpracování tahů pomocí knihovny python-chess.

        Detailní struktura požadavku, pravidla validace a formát odpovědi
        budou specifikovány po implementaci herní logiky.
        """,
    }

    draw_offer = {
        "summary": "Odeslání nabídky remízy",
        "description": """
        Umožní aktuálně přihlášenému hráči nabídnout soupeři ukončení
        rozehrané partie remízou.

        **Průběh operace:**
        - Ověří existenci hry a účast uživatele.
        - Zkontroluje stav hry `playing`.
        - Ověří, zda již existuje aktivní nabídka remízy.
        - Pokud uživatel již vlastní nabídku odeslal, vrátí chybu.
        - Pokud nabídku odeslal soupeř, nabídka je přijata a hra končí remízou.
        - Pokud nabídka neexistuje, vytvoří novou nabídku remízy.
        - Uloží změny do databáze.

        **Podmínky:**
        - Uživatel musí být přihlášen a musí být účastníkem hry.
        - Hra musí být ve stavu `playing`.
        - Uživatel nesmí mít vlastní aktivní nabídku remízy.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není účastníkem hry.
        - **404 Not Found** – hra nebyla nalezena.
        - **405 Method Not Allowed** – hra není rozehraná nebo již byla ukončena.
        - **409 Conflict** – uživatel již odeslal vlastní nabídku remízy.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel není účastníkem hry."},
            404: {"description": "Hra nebyla nalezena."},
            405: {"description": "Hra není rozehraná nebo již byla ukončena."},
            409: {"description": "Uživatel již odeslal vlastní nabídku remízy."},
        },
    }

    draw_accept = {
        "summary": "Přijetí nabídky remízy",
        "description": """
        Přijme aktivní nabídku remízy od soupeře a ukončí rozehranou
        partii nerozhodným výsledkem.

        **Průběh operace:**
        - Ověří existenci hry a účast uživatele.
        - Zkontroluje stav hry `playing`.
        - Ověří existenci aktivní nabídky remízy.
        - Zkontroluje, zda nabídku odeslal soupeř.
        - Aktualizuje statistiky obou hráčů.
        - Nastaví výsledek hry na remízu.
        - Uloží změny do databáze.

        Po přijetí nabídky se oběma hráčům zvýší počet remíz
        a ELO hodnocení se nezmění.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není oprávněn přijmout nabídku.
        - **404 Not Found** – hra nebo některý z hráčů nebyl nalezen.
        - **405 Method Not Allowed** – hra není rozehraná nebo neexistuje
          aktivní nabídka remízy.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel není oprávněn přijmout nabídku remízy."},
            404: {"description": "Hra nebo některý z hráčů nebyl nalezen."},
            405: {"description": "Hra není rozehraná nebo neexistuje aktivní nabídka remízy."},
        },
    }

    draw_decline = {
        "summary": "Odmítnutí nabídky remízy",
        "description": """
        Odmítne aktivní nabídku remízy od soupeře a umožní pokračování
        rozehrané partie.

        **Průběh operace:**
        - Ověří existenci hry a účast uživatele.
        - Zkontroluje stav hry `playing`.
        - Ověří existenci aktivní nabídky remízy.
        - Zkontroluje, zda nabídku odeslal soupeř.
        - Odstraní aktivní nabídku remízy.
        - Uloží změny do databáze.

        Po odmítnutí nabídky hra pokračuje bez změny výsledku.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemůže odmítnout vlastní nabídku.
        - **404 Not Found** – hra nebyla nalezena.
        - **405 Method Not Allowed** – hra není rozehraná nebo neexistuje
          aktivní nabídka remízy.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemůže odmítnout vlastní nabídku remízy."},
            404: {"description": "Hra nebyla nalezena."},
            405: {"description": "Hra není rozehraná nebo nebyla nabídnuta remíza."},
        },
    }

    draw_cancel = {
        "summary": "Zrušení vlastní nabídky remízy",
        "description": """
        Umožní aktuálně přihlášenému hráči zrušit vlastní aktivní nabídku remízy.

        **Průběh operace:**
        - Ověří existenci hry a účast uživatele.
        - Zkontroluje stav hry `playing`.
        - Ověří existenci aktivní nabídky remízy.
        - Zkontroluje, zda nabídku odeslal aktuální uživatel.
        - Odstraní aktivní nabídku remízy.
        - Uloží změny do databáze.

        Po úspěšném zrušení nabídka přestává být aktivní
        a hra může pokračovat.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel se pokouší zrušit nabídku soupeře.
        - **404 Not Found** – hra nebyla nalezena.
        - **405 Method Not Allowed** – hra není rozehraná nebo neexistuje
          aktivní nabídka remízy.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemůže zrušit nabídku soupeře."},
            404: {"description": "Hra nebyla nalezena."},
            405: {"description": "Hra není rozehraná nebo nebyla nabídnuta remíza."},
        },
    }

    remove_game = {
        "summary": "Odstranění herní místnosti",
        "description": """
        Odstraní existující herní místnost, ve které je aktuálně přihlášený
        uživatel jedním z hráčů.

        **Průběh operace:**
        - Vyhledá hru podle jejího UUID prostřednictvím závislosti `get_user_game`.
        - Ověří, zda je aktuálně přihlášený uživatel účastníkem hry.
        - Zkontroluje, zda je hra ve stavu `waiting`.
        - Odstraní herní místnost z databáze.
        - Potvrdí změny v databázi.

        **Parametry:**
        - `game_id` – UUID identifikátor herní místnosti, která má být odstraněna.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Uživatel musí být jedním z účastníků hry.
        - Hra musí být ve stavu `waiting`.
        - Odstranit lze pouze hru, která ještě nebyla zahájena.

        **Možné chyby:**
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není účastníkem dané hry.
        - **404 Not Found** – hra nebyla nalezena.
        - **405 Method Not Allowed** – hra již byla zahájena nebo ukončena.

        Po úspěšném odstranění vrací endpoint potvrzení operace.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel není účastníkem dané hry."},
            404: {"description": "Hra nebyla nalezena."},
            405: {"description": "Hra již byla zahájena nebo ukončena."},
        },
    }

    rematch_invite = {
        "summary": "Odeslání pozvánky k odvetné hře",
        "description": """
        Odešle soupeři pozvánku k odehrání nové partie po dokončení
        předchozí hry.

        **Průběh operace:**
        - Ověří, zda je původní hra ve stavu `finished`.
        - Zkontroluje, zda je aktuálně přihlášený uživatel účastníkem hry.
        - Ověří, zda od ukončení hry neuplynulo více než 60 sekund.
        - Zkontroluje, zda již není odvetná hra uzavřena.
        - Ověří, zda již neexistuje aktivní pozvánka k odvetě.
        - Určí soupeře, kterému bude pozvánka odeslána.
        - Vytvoří pozvánku obsahující identifikátory původní hry,
          odesílatele a příjemce.
        - Uloží pozvánku do Redis s omezenou dobou platnosti.

        **Parametry:**
        - `game_id` – UUID identifikátor dokončené hry.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Uživatel musí být účastníkem původní hry.
        - Původní hra musí být ve stavu `finished`.
        - Od ukončení hry nesmí uplynout více než 60 sekund.
        - Pro původní hru nesmí být odvetná hra již uzavřena.
        - Nesmí existovat jiná aktivní pozvánka k odvetě.

        Pozvánka je uložena v Redis a její platnost odpovídá
        zbývající části 60sekundového časového limitu.

        **Možné chyby:**
        - **400 Bad Request** – vypršel časový limit pro odvetu
          nebo již není odvetná hra dostupná.
        - **403 Forbidden** – uživatel není účastníkem hry.
        - **405 Method Not Allowed** – původní hra není dokončena.
        - **409 Conflict** – pozvánka k odvetě již existuje.
        """,
        "responses": {
            400: {"description": "Vypršel časový limit nebo odvetná hra již není dostupná."},
            403: {"description": "Uživatel není účastníkem hry."},
            405: {"description": "Původní hra není dokončena."},
            409: {"description": "Pozvánka k odvetě již existuje."},
        },
    }

    rematch_accept = {
        "summary": "Přijetí pozvánky k odvetné hře",
        "description": """
        Přijme aktivní pozvánku k odvetné hře a vytvoří novou herní
        místnost mezi původními účastníky.

        **Průběh operace:**
        - Ověří, zda je aktuálně přihlášený uživatel účastníkem původní hry.
        - Zkontroluje, zda je původní hra ve stavu `finished`.
        - Vyhledá pozvánku k odvetě v Redis.
        - Ověří, zda pozvánku neodeslal aktuální uživatel.
        - Prohodí hráčské pozice oproti původní hře.
        - Připraví novou hru se stejnou časovou kontrolou a nastavením hodnocení.
        - Obnoví počáteční čas obou hráčů.
        - Nastaví novou hru do stavu `playing`.
        - Vytvoří novou herní místnost a uloží ji do databáze.
        - Odstraní původní pozvánku z Redis.
        - Označí možnost odvety jako uzavřenou.

        **Parametry:**
        - `game_id` – UUID identifikátor původní dokončené hry.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Uživatel musí být účastníkem původní hry.
        - Původní hra musí být ve stavu `finished`.
        - Pro původní hru musí existovat aktivní pozvánka k odvetě.
        - Uživatel nesmí přijmout vlastní pozvánku.

        Nová hra zachovává původní časovou kontrolu a nastavení
        hodnocené partie. Barvy hráčů jsou oproti původní hře prohozeny.

        **Možné chyby:**
        - **403 Forbidden** – uživatel není účastníkem hry nebo se pokouší
          přijmout vlastní pozvánku.
        - **404 Not Found** – pozvánka k odvetě nebyla nalezena.
        - **405 Method Not Allowed** – původní hra není dokončena.
        """,
        "responses": {
            403: {"description": "Uživatel není oprávněn přijmout tuto pozvánku."},
            404: {"description": "Pozvánka k odvetě nebyla nalezena."},
            405: {"description": "Původní hra není dokončena."},
        },
    }

    rematch_decline = {
        "summary": "Odmítnutí pozvánky k odvetné hře",
        "description": """
        Odmítne aktivní pozvánku k odvetné hře od soupeře.

        **Průběh operace:**
        - Ověří, zda je aktuálně přihlášený uživatel účastníkem původní hry.
        - Zkontroluje, zda je původní hra ve stavu `finished`.
        - Vyhledá pozvánku k odvetě v Redis.
        - Ověří, zda pozvánku neodeslal aktuální uživatel.
        - Odstraní pozvánku k odvetě z Redis.
        - Označí možnost odvety jako uzavřenou.

        **Parametry:**
        - `game_id` – UUID identifikátor původní dokončené hry.

        **Podmínky:**
        - Uživatel musí být přihlášen.
        - Uživatel musí být účastníkem původní hry.
        - Původní hra musí být ve stavu `finished`.
        - Pro původní hru musí existovat aktivní pozvánka k odvetě.
        - Uživatel může odmítnout pouze pozvánku od soupeře.

        Po odmítnutí je pozvánka odstraněna a možnost odvety
        pro původní hru je uzavřena na dobu 60 sekund.

        **Možné chyby:**
        - **403 Forbidden** – uživatel není účastníkem hry nebo se pokouší
          odmítnout vlastní pozvánku.
        - **404 Not Found** – pozvánka k odvetě nebyla nalezena.
        - **405 Method Not Allowed** – původní hra není dokončena.
        """,
        "responses": {
            403: {"description": "Uživatel není oprávněn odmítnout tuto pozvánku."},
            404: {"description": "Pozvánka k odvetě nebyla nalezena."},
            405: {"description": "Původní hra není dokončena."},
        },
    }


