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