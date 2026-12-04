class FriendsDocumentation:
    get_friends = {
        "summary": "Získání seznamu přátel",
        "description": """
        Vrátí seznam všech přátel aktuálně přihlášeného uživatele.

        Průběh operace:
        - Načte všechna přijatá přátelství uživatele.
        - U každého přátelství určí druhého účastníka.
        - Vrátí informace o příteli a datum vytvoření přátelství.

        Struktura odpovědi:
        - `friend` – základní informace o příteli.
        - `created_at` – datum vytvoření přátelství.

        Endpoint vyžaduje autentizaci.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
        },
    }

    get_requests = {
        "summary": "Získání příchozích žádostí o přátelství",
        "description": """
        Vrátí seznam příchozích žádostí o přátelství aktuálně přihlášeného uživatele.

        Průběh operace:
        - Načte žádosti o přátelství určené aktuálnímu uživateli.
        - U každé žádosti vrátí informace o uživateli, který ji odeslal.
        - Vrátí také datum vytvoření žádosti.

        Struktura odpovědi:
        - `requester` – informace o uživateli, který odeslal žádost.
        - `created_at` – datum vytvoření žádosti.

        Endpoint vyžaduje autentizaci.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
        },
    }

    request_friend = {
        "summary": "Odeslání žádosti o přátelství",
        "description": """
        Odešle žádost o přátelství vybranému uživateli.

        Průběh operace:
        - Ověří existenci aktuálně přihlášeného uživatele.
        - Zkontroluje, zda uživatel neposílá žádost sám sobě.
        - Ověří existenci cílového uživatele.
        - Zkontroluje, zda mezi uživateli již neexistuje záznam
          o žádosti nebo přátelství.
        - Vytvoří novou žádost o přátelství.
        - Uloží změny do databáze.

        Parametry:
        - `friend_id` – UUID uživatele, kterému je žádost odeslána.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Cílový uživatel musí existovat.
        - Uživatel nemůže poslat žádost sám sobě.
        - Mezi uživateli nesmí již existovat žádost nebo jiný
          záznam o jejich vztahu.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemůže odeslat žádost tomuto uživateli.
        - **404 Not Found** – aktuální uživatel nebo cílový uživatel nebyl nalezen.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Žádost tomuto uživateli nelze odeslat."},
            404: {"description": "Aktuální uživatel nebo cílový uživatel nebyl nalezen."},
        },
    }

    accept_request = {
        "summary": "Přijetí žádosti o přátelství",
        "description": """
        Přijme příchozí žádost o přátelství od vybraného uživatele.

        Průběh operace:
        - Vyhledá existující žádost mezi aktuálním uživatelem a odesílatelem.
        - Ověří, zda žádost existuje.
        - Zkontroluje, zda je žádost stále ve stavu `pending`.
        - Ověří, zda je aktuální uživatel příjemcem žádosti.
        - Změní stav žádosti na přijatou.
        - Uloží změny do databáze.

        Parametry:
        - `friend_id` – UUID uživatele, který žádost odeslal.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Žádost musí existovat.
        - Žádost musí být ve stavu `pending`.
        - Žádost může přijmout pouze její příjemce.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není oprávněn žádost přijmout
          nebo žádost není ve správném stavu.
        - **404 Not Found** – žádost nebyla nalezena.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemůže tuto žádost přijmout."},
            404: {"description": "Žádost o přátelství nebyla nalezena."},
        },
    }

    remove_friend = {
        "summary": "Odebrání přítele",
        "description": """
        Odebere vybraného uživatele ze seznamu přátel aktuálně přihlášeného uživatele.

        Průběh operace:
        - Vyhledá existující vztah mezi oběma uživateli.
        - Ověří, zda vztah existuje a je ve stavu `accepted`.
        - Odstraní záznam o přátelství z databáze.

        Parametry:
        - `friend_id` – UUID uživatele, kterého chce aktuální uživatel odebrat
          ze seznamu přátel.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Mezi uživateli musí existovat přátelství ve stavu `accepted`.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **404 Not Found** – přátelství nebylo nalezeno.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Přátelství nebylo nalezeno."},
        },
    }

    decline_request = {
        "summary": "Odmítnutí žádosti o přátelství",
        "description": """
        Odmítne příchozí žádost o přátelství od vybraného uživatele.

        Průběh operace:
        - Vyhledá žádost mezi aktuálním uživatelem a odesílatelem.
        - Ověří existenci žádosti.
        - Zkontroluje, zda je žádost ve stavu `pending`.
        - Ověří, zda je aktuální uživatel příjemcem žádosti.
        - Odstraní žádost z databáze.

        Parametry:
        - `friend_id` – UUID uživatele, který žádost odeslal.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Žádost musí existovat a být ve stavu `pending`.
        - Žádost může odmítnout pouze její příjemce.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není oprávněn žádost odmítnout
          nebo žádost není ve správném stavu.
        - **404 Not Found** – žádost nebyla nalezena.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemůže tuto žádost odmítnout."},
            404: {"description": "Žádost o přátelství nebyla nalezena."},
        },
    }

    block_user = {
        "summary": "Zablokování uživatele",
        "description": """
        Zablokuje vybraného uživatele.

        Průběh operace:
        - Vyhledá existující vztah mezi aktuálním uživatelem a cílovým uživatelem.
        - Ověří existenci tohoto vztahu.
        - Zkontroluje, zda uživatel již není zablokován.
        - Ověří, zda mezi uživateli již neexistuje aktivní přátelství.
        - Změní stav vztahu na `blocked`.
        - Uloží změny do databáze.

        Parametry:
        - `friend_id` – UUID uživatele, kterého chce aktuální uživatel zablokovat.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Mezi uživateli musí existovat záznam o jejich vztahu.
        - Uživatel nesmí být již zablokován.
        - Uživatel nesmí být aktuálně přítelem cílového uživatele.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel je již zablokován nebo je cílový uživatel
          aktuálně přítelem.
        - **404 Not Found** – záznam o vztahu mezi uživateli nebyl nalezen.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatele nelze zablokovat v jeho aktuálním stavu."},
            404: {"description": "Záznam o vztahu mezi uživateli nebyl nalezen."},
        },
    }

    unblock_user = {
        "summary": "Odblokování uživatele",
        "description": """
        Odblokuje dříve zablokovaného uživatele.

        Průběh operace:
        - Vyhledá záznam o vztahu mezi aktuálním uživatelem a cílovým uživatelem.
        - Ověří, zda záznam existuje a je ve stavu `blocked`.
        - Odstraní záznam o blokaci z databáze.

        Parametry:
        - `friend_id` – UUID uživatele, kterého chce aktuální uživatel odblokovat.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Mezi uživateli musí existovat záznam ve stavu `blocked`.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **404 Not Found** – uživatel není nalezen v seznamu blokovaných
          nebo záznam o blokaci neexistuje.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Uživatel není v seznamu blokovaných."},
        },
    }
