class AdminDocumentation:
    get_pending_complaints = {
        "summary": "Získání nevyřízených hlášení",
        "description": """
        Vrátí seznam hlášení uživatelů, která dosud nebyla vyřízena.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel přihlášen.
        - Ověří, zda uživatel existuje.
        - Zkontroluje, zda se e-mailová adresa uživatele nachází
          v seznamu povolených administrátorů.
        - Načte nevyřízená hlášení z databáze.
        - Vrátí seznam hlášení včetně základních informací o jejich obsahu,
          odesílateli, nahlášeném uživateli a případné související hře
          nebo zprávě.

        Parametry:
        - `limit` – maximální počet vrácených hlášení (výchozí hodnota 10,
          minimální hodnota 1, maximální hodnota 100).
        - `offset` – počet hlášení, která budou přeskočena (výchozí hodnota 0, minimální hodnota 0).
          Slouží pro stránkování výsledků.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí existovat v databázi.
        - Uživatel musí být administrátorem, tedy jeho e-mailová adresa
          musí být uvedena v konfiguraci `config.admins.emails`.
        - Parametr `limit` musí být v rozsahu 1–100.
        - Parametr `offset` nesmí být záporný.

        Návratová hodnota:
        - Seznam nevyřízených hlášení obsahující:
          - `id` – UUID hlášení.
          - `type` – typ hlášení (např. `cheating`, `spam`, `insult`,
            `stalling`, `other`).
          - `sender_id` – UUID uživatele, který hlášení podal.
          - `suspect_id` – UUID nahlášeného uživatele.
          - `game_id` – UUID související hry nebo `null`.
          - `message_id` – UUID související zprávy nebo `null`.
          - `reason` – důvod podání hlášení.
          - `status` – aktuální stav hlášení.
          - `reviewed_by` – e-mail administrátora, který hlášení posoudil,
            nebo `null`, pokud ještě nebylo posouzeno.
          - `created_at` – datum a čas vytvoření hlášení.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – uživatel nebyl nalezen.
        - **422 Unprocessable Entity** – neplatné vstupní parametry.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Uživatel nebyl nalezen."},
            422: {"description": "Neplatné vstupní parametry."},
        },
    }
    complaint_solution = {
        "summary": "Vyřízení hlášení",
        "description": """
        Změní stav hlášení na vyřízené nebo zamítnuté.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel administrátorem.
        - Vyhledá hlášení podle zadaného UUID.
        - Ověří, zda hlášení existuje.
        - Změní stav hlášení podle zadaného výsledku.
        - Uloží e-mail administrátora, který hlášení vyřídil.
        - Provede uložení změn do databáze.

        Parametry:
        - `complaint_id` – UUID hlášení, které má být vyřízeno.
        - `result` – výsledek posouzení hlášení:
          - `resolved` – hlášení bylo uznáno.
          - `rejected` – hlášení bylo zamítnuto.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí mít administrátorská oprávnění.
        - Hlášení musí existovat.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – hlášení nebylo nalezeno.
        - **422 Unprocessable Entity** – neplatná vstupní data.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Hlášení nebylo nalezeno."},
            422: {"description": "Neplatná vstupní data."},
        },
    }

    ban_user = {
        "summary": "Zablokování uživatele",
        "description": """
        Zablokuje konkrétního uživatele a uloží důvod blokace.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel administrátorem.
        - Vyhledá uživatele podle zadaného UUID.
        - Ověří, zda uživatel existuje.
        - Zkontroluje, zda uživatel již není zablokován.
        - Ověří, zda se nejedná o administrátora.
        - Nastaví uživateli stav zablokování a uloží důvod blokace.
        - Uloží informaci o blokaci do úložiště cache.
        - Provede uložení změn do databáze.

        Parametry:
        - `user_id` – UUID uživatele, kterého chce administrátor zablokovat.
        - `reason` – důvod zablokování uživatele.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí mít administrátorská oprávnění.
        - Cílový uživatel musí existovat.
        - Cílový uživatel nesmí být již zablokován.
        - Administrátory nelze zablokovat.

        Možné chyby:
        - **400 Bad Request** – uživatel je již zablokován.
        - **400 Bad Request** – administrátora nelze zablokovat.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – cílový uživatel nebyl nalezen.
        - **422 Unprocessable Entity** – neplatná vstupní data.
        """,
        "responses": {
            400: {"description": "Uživatel je již zablokován nebo se jedná o administrátora."},
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Cílový uživatel nebyl nalezen."},
            422: {"description": "Neplatná vstupní data."},
        },
    }

    mute_user = {
        "summary": "Ztlumení uživatele",
        "description": """
        Ztlumí konkrétního uživatele a uloží důvod udělení tohoto omezení.
        Ztlumený uživatel má omezenou možnost komunikace.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel administrátorem.
        - Vyhledá uživatele podle zadaného UUID.
        - Ověří, zda uživatel existuje.
        - Zkontroluje, zda uživatel již není ztlumen.
        - Ověří, zda se nejedná o administrátora.
        - Nastaví uživateli stav ztlumení a uloží důvod omezení.
        - Provede uložení změn do databáze.

        Parametry:
        - `user_id` – UUID uživatele, kterého chce administrátor ztlumit.
        - `reason` – důvod ztlumení uživatele.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí mít administrátorská oprávnění.
        - Cílový uživatel musí existovat.
        - Cílový uživatel nesmí být již ztlumen.
        - Administrátory nelze ztlumit.

        Možné chyby:
        - **400 Bad Request** – uživatel je již ztlumen.
        - **400 Bad Request** – administrátora nelze ztlumit.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – cílový uživatel nebyl nalezen.
        - **422 Unprocessable Entity** – neplatná vstupní data.
        """,
        "responses": {
            400: {"description": "Uživatel je již ztlumen nebo se jedná o administrátora."},
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Cílový uživatel nebyl nalezen."},
            422: {"description": "Neplatná vstupní data."},
        },
    }

    unban_user = {
        "summary": "Odblokování uživatele",
        "description": """
        Odebere blokaci konkrétnímu uživateli a umožní mu opětovné využívání účtu
        bez omezení vyplývajících z blokace.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel administrátorem.
        - Vyhledá uživatele podle zadaného UUID.
        - Ověří, zda uživatel existuje.
        - Zkontroluje, zda je uživatel skutečně zablokován.
        - Odebere uživateli stav zablokování.
        - Odstraní informaci o blokaci z úložiště cache.
        - Provede uložení změn do databáze.

        Parametry:
        - `user_id` – UUID uživatele, kterého chce administrátor odblokovat.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí mít administrátorská oprávnění.
        - Cílový uživatel musí existovat.
        - Cílový uživatel musí být aktuálně zablokován.

        Možné chyby:
        - **400 Bad Request** – uživatel není zablokován.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – cílový uživatel nebyl nalezen.
        """,
        "responses": {
            400: {"description": "Uživatel není zablokován."},
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Cílový uživatel nebyl nalezen."},
        },
    }

    unmute_user = {
        "summary": "Zrušení ztlumení uživatele",
        "description": """
        Odebere ztlumení konkrétnímu uživateli a obnoví jeho možnost komunikace.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel administrátorem.
        - Vyhledá uživatele podle zadaného UUID.
        - Ověří, zda uživatel existuje.
        - Zkontroluje, zda je uživatel skutečně ztlumen.
        - Odebere uživateli stav ztlumení.
        - Provede uložení změn do databáze.

        Parametry:
        - `user_id` – UUID uživatele, kterému chce administrátor zrušit ztlumení.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí mít administrátorská oprávnění.
        - Cílový uživatel musí existovat.
        - Cílový uživatel musí být aktuálně ztlumen.

        Možné chyby:
        - **400 Bad Request** – uživatel není ztlumen.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – cílový uživatel nebyl nalezen.
        """,
        "responses": {
            400: {"description": "Uživatel není ztlumen."},
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Cílový uživatel nebyl nalezen."},
        },
    }
    get_complaint = {
        "summary": "Získání detailu hlášení",
        "description": """
        Vrátí kompletní informace o konkrétním hlášení včetně souvisejících údajů.
        Endpoint je dostupný pouze administrátorům.

        Průběh operace:
        - Ověří, zda je aktuální uživatel přihlášen.
        - Ověří, zda má aktuální uživatel administrátorská oprávnění.
        - Vyhledá hlášení podle zadaného UUID.
        - Ověří, zda hlášení existuje.
        - Vrátí detail hlášení včetně dostupných informací o souvisejících
          uživatelích, hře nebo zprávě.

        Parametry:
        - `complaint_id` – UUID hlášení, jehož detail chce administrátor získat.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí mít administrátorská oprávnění.
        - Hlášení musí existovat v databázi.

        Návratová hodnota:
        - Detail hlášení podle schématu `ComplaintResponseSchema`.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel nemá administrátorská oprávnění.
        - **404 Not Found** – hlášení nebylo nalezeno.
        - **422 Unprocessable Entity** – neplatné UUID hlášení.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel nemá administrátorská oprávnění."},
            404: {"description": "Hlášení nebylo nalezeno."},
            422: {"description": "Neplatné UUID hlášení."},
        },
    }