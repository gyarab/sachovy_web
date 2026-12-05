class ChatDocumentation:
    send_message = {
        "summary": "Odeslání zprávy do hry",
        "description": """
        Odešle novou zprávu do chatu konkrétní hry.

        Průběh operace:
        - Ověří, zda je aktuální uživatel účastníkem dané hry.
        - Ověří, zda hra již byla zahájena.
        - Vytvoří novou zprávu s textem zadaným uživatelem.
        - Přiřadí zprávu aktuálnímu uživateli a konkrétní hře.
        - Uloží zprávu do databáze.
        - Načte vytvořenou zprávu včetně informací o odesílateli a vrátí ji.

        Parametry:
        - `game_id` – UUID hry, do které chce uživatel odeslat zprávu.
        - `text` – text zprávy (1–1000 znaků).

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí být jedním z účastníků dané hry (bílý nebo černý hráč).
        - Hra musí být zahájena (nesmí být ve stavu `waiting`).
        - Text zprávy nesmí být prázdný a nesmí překročit 1000 znaků.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není účastníkem dané hry.
        - **403 Forbidden** – hra ještě nebyla zahájena.
        - **422 Unprocessable Entity** – neplatná vstupní data, například prázdný text
          nebo text delší než 1000 znaků.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel není účastníkem hry nebo hra ještě nebyla zahájena."},
            422: {"description": "Neplatná vstupní data."},
        },
    }

    get_game_messages = {
        "summary": "Získání zpráv z chatu hry",
        "description": """
        Vrátí seznam všech zpráv odeslaných v rámci konkrétní hry.

        Průběh operace:
        - Ověří, zda je aktuální uživatel účastníkem dané hry.
        - Načte všechny zprávy přiřazené ke konkrétní hře.
        - Vrátí seznam zpráv včetně informací o jejich odesílatelích.

        Parametry:
        - `game_id` – UUID hry, jejíž zprávy chce uživatel získat.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel musí být jedním z účastníků dané hry (bílý nebo černý hráč).

        Návratová hodnota:
        - Seznam zpráv obsahující:
          - `id` – UUID zprávy.
          - `sender` – informace o odesílateli (UUID, jméno a URL avataru).
          - `game_id` – UUID hry, ke které zpráva patří.
          - `text` – obsah zprávy.
          - `created_at` – datum a čas vytvoření zprávy.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **403 Forbidden** – uživatel není účastníkem dané hry.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            403: {"description": "Uživatel není účastníkem dané hry."},
        },
    }