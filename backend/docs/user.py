class UserDocumentation:
    registration = {
        "summary": "Zahájení registrace uživatele",
        "description": """
        Zahájí registraci nového uživatele a odešle ověřovací kód
        na zadanou e-mailovou adresu.

        Průběh registrace:
        - Přijme e-mail, heslo a uživatelské jméno.
        - Ověří, zda již e-mailová adresa není registrována.
        - Zkontroluje, zda již neprobíhá proces registrace.
        - Vygeneruje šestimístný ověřovací kód.
        - Zahashuje heslo a uloží registrační údaje do Redis.
        - Odešle ověřovací kód na e-mail uživatele.

        Ověřovací kód je platný 10 minut.

        Po obdržení kódu musí uživatel pokračovat na endpoint
        `/users/registration/verify`.

        Možné chyby:
        - **409 Conflict** – e-mailová adresa je již registrována.
        """,
        "responses": {
            409: {"description": "E-mailová adresa je již registrována."},
        },
        "status_code": 200,
    }

    registration_verify = {
        "summary": "Dokončení registrace pomocí ověřovacího kódu",
        "description": """
        Dokončí registraci uživatele pomocí ověřovacího kódu
        zaslaného na jeho e-mailovou adresu.

        Průběh ověření:
        - Ověří existenci dočasných registračních údajů v Redis.
        - Zkontroluje správnost a platnost ověřovacího kódu.
        - Po úspěšném ověření vytvoří uživatele v databázi.
        - Odstraní dočasné registrační údaje z Redis.
        - Vytvoří přihlašovací session uživatele.
        - Uloží identifikátor session do HTTP cookie session_id.

        Platnost kódu je 10 minut.
        Uživatel má maximálně 5 neúspěšných pokusů.
        Po překročení limitu musí registraci zahájit znovu.

        Možné chyby:
        - **400 Bad Request** – neplatný nebo expirovaný kód.
        - **429 Too Many Requests** – překročen maximální počet pokusů.
        """,
        "responses": {
            400: {"description": "Neplatný nebo expirovaný ověřovací kód."},
            429: {"description": "Překročen maximální počet pokusů o ověření."},
        },
    }

    login = {
        "summary": "Přihlášení uživatele",
        "description": """
        Přihlásí existujícího uživatele do aplikace pomocí e-mailové adresy
        a hesla.

        Průběh přihlášení:
        - Vyhledá uživatele podle e-mailové adresy.
        - Ověří správnost zadaného hesla.
        - Vytvoří novou přihlašovací session.
        - Uloží session do Redis.
        - Předá identifikátor session klientovi prostřednictvím HTTP cookie.

        Cookie session_id je nastavena jako HttpOnly a SameSite=Lax.

        Pokud požadavek obsahuje předchozí session cookie,
        odpovídající session v Redis je před vytvořením nové odstraněna.

        Možné chyby:
        - **401 Unauthorized** – nesprávná e-mailová adresa nebo heslo.
        """,
        "responses": {
            401: {"description": "Nesprávná e-mailová adresa nebo heslo."},
        },
    }

    logout = {
        "summary": "Odhlášení uživatele",
        "description": """
        Odhlásí aktuálně přihlášeného uživatele a ukončí jeho session.

        Průběh odhlášení:
        - Získá identifikátor session z HTTP cookie session_id.
        - Odstraní odpovídající session z Redis.
        - Odstraní cookie session_id z prohlížeče.

        Po úspěšném odhlášení již nelze původní session použít
        k autentizaci uživatele.

        Možné chyby:
        - **401 Unauthorized** – požadavek neobsahuje session cookie.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
        },
    }

    current_user = {
        "summary": "Získání informací o aktuálním uživateli",
        "description": """
        Vrátí informace o aktuálně přihlášeném uživateli.

        Identita uživatele je ověřena pomocí závislosti get_current_user.

        Odpověď obsahuje:
        - UUID uživatele.
        - Uživatelské jméno.
        - E-mailovou adresu.
        - URL profilového obrázku.
        - ELO hodnocení.
        - Počet výher, proher a remíz.

        Endpoint vyžaduje platnou přihlašovací session.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen nebo nemá platnou session.
        - **404 Not Found** – uživatel nebyl nalezen.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Uživatel nebyl nalezen."},
        },
    }

    get_user = {
        "summary": "Získání veřejného profilu uživatele",
        "description": """
        Vrátí veřejně dostupné informace o uživateli podle jeho UUID.

        Endpoint umožňuje zobrazit profil libovolného uživatele
        bez nutnosti přihlášení.

        Parametry:
        - user_id – UUID identifikátor hledaného uživatele.

        Odpověď obsahuje informace definované v UserResponseSchema.

        Možné chyby:
        - **404 Not Found** – uživatel nebyl nalezen.
        """,
        "responses": {
            404: {"description": "Uživatel nebyl nalezen."},
        },
    }

    change_name = {
        "summary": "Změna uživatelského jména",
        "description": """
        Změní uživatelské jméno aktuálně přihlášeného uživatele.

        Průběh změny:
        - Přijme nové uživatelské jméno.
        - Identifikuje uživatele pomocí přihlašovací session.
        - Ověří existenci uživatele v databázi.
        - Aktualizuje uživatelské jméno.
        - Potvrdí změny v databázi.

        Omezení:
        - Změnu může provést pouze přihlášený uživatel.
        - Uživatel může změnit pouze své vlastní jméno.
        - Nové jméno musí obsahovat 3 až 50 znaků.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **404 Not Found** – uživatel nebyl nalezen.
        - **422 Unprocessable Entity** – neplatné uživatelské jméno.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Uživatel nebyl nalezen."},
            422: {"description": "Neplatné uživatelské jméno."},
        },
    }

    upload_avatar = {
        "summary": "Nahrání nebo změna profilového obrázku",
        "description": """
        Nahraje nový profilový obrázek aktuálně přihlášeného uživatele
        nebo nahradí jeho stávající obrázek.

        Průběh zpracování:
        1. Přijme obrazový soubor ve formátu multipart/form-data.
        2. Zkontroluje maximální velikost souboru 5 MB.
        3. Ověří platnost obrázku pomocí knihovny Pillow.
        4. Převede obrázek do barevného prostoru RGB.
        5. Zmenší obrázek na maximální rozměry 256 × 256 px.
        6. Převede obrázek do formátu WEBP.
        7. Uloží obrázek do adresáře backend/media/avatars.
        8. Aktualizuje avatar_url uživatele v databázi.
        9. Po úspěšné aktualizaci odstraní předchozí obrázek,
           pokud existuje.

        Omezení:
        - Maximální velikost nahrávaného souboru je 5 MB.
        - Výsledný obrázek je uložen ve formátu WEBP.
        - Maximální rozměry jsou 256 × 256 px.
        - Nahrávání vyžaduje přihlášení.

        Možné chyby:
        - **400 Bad Request** – neplatný obrazový soubor.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **404 Not Found** – uživatel nebyl nalezen.
        - **413 Payload Too Large** – soubor překročil 5 MB.
        - **422 Unprocessable Entity** – nebyl předán požadovaný soubor.
        """,
        "responses": {
            400: {"description": "Nahraný soubor není platným obrázkem."},
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Uživatel nebyl nalezen."},
            413: {"description": "Soubor překročil maximální velikost 5 MB."},
            422: {"description": "Nebyl předán požadovaný obrazový soubor."},
        },
    }

    change_password = {
        "summary": "Změna hesla uživatele",
        "description": """
        Změní heslo aktuálně přihlášeného uživatele.

        Požadované údaje:
        - old_password – současné heslo.
        - new_password – nové heslo.
        - confirm_password – potvrzení nového hesla.

        Průběh změny:
        1. Ověří existenci uživatele v databázi.
        2. Zkontroluje správnost současného hesla.
        3. Ověří shodu nového hesla a jeho potvrzení.
        4. Zahashuje nové heslo.
        5. Aktualizuje hash hesla v databázi.
        6. Potvrdí změny v databázi.

        Nové heslo musí obsahovat minimálně 5 znaků.

        Možné chyby:
        - **400 Bad Request** – nová hesla se neshodují.
        - **401 Unauthorized** – současné heslo není správné.
        - **404 Not Found** – uživatel nebyl nalezen.
        - **422 Unprocessable Entity** – neplatné vstupní údaje.
        """,
        "responses": {
            400: {"description": "Nová hesla se neshodují."},
            401: {"description": "Současné heslo není správné."},
            404: {"description": "Uživatel nebyl nalezen."},
            422: {"description": "Neplatné vstupní údaje."},
        },
    }

    leaderboard = {
        "summary": "Získání globálního žebříčku uživatelů",
        "description": """
        Vrátí aktuální žebříček uživatelů podle jejich herního výkonu.

        Žebříček využívá herní statistiky a ELO hodnocení uživatelů.

        Odpověď obsahuje:
        - Seznam uživatelů v žebříčku.
        - Herní statistiky jednotlivých uživatelů.
        - ELO hodnocení.
        - Informace o aktuální pozici přihlášeného uživatele.

        Konkrétní struktura odpovědi je určena implementací metody
        UserRepository.get_leaderboard().

        Endpoint je dostupný pouze přihlášeným uživatelům.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
        },
    }

    user_games = {
        "summary": "Získání historie her uživatele",
        "description": """
        Vrátí stránkovaný seznam her, kterých se aktuálně přihlášený
        uživatel zúčastnil.

        Výsledky jsou získávány prostřednictvím GameService.get_user_games().

        Parametry stránkování:

        - limit – maximální počet her vrácených v jedné odpovědi.
          Povolený rozsah je 1 až 100. Výchozí hodnota je 20.
        - offset – počet záznamů přeskočených od začátku seznamu.
          Výchozí hodnota je 0.

        Příklady použití:

        - První stránka: /users/games?limit=20&offset=0
        - Druhá stránka: /users/games?limit=20&offset=20
        - Třetí stránka: /users/games?limit=20&offset=40

        Odpověď odpovídá schématu PaginatedGamesResponse.

        Endpoint vyžaduje platnou přihlašovací session.

        Možné chyby:
        - **401 Unauthorized** – uživatel není přihlášen.
        - **422 Unprocessable Entity** – neplatná hodnota limit nebo offset.
        """,
        "responses": {
            401: {"description": "Uživatel není přihlášen."},
            422: {"description": "Neplatné parametry stránkování."},
        },
    }
    set_complaint = {
        "summary": "Nahlášení uživatele",
        "description": """
        Vytvoří nové hlášení (stížnost) na konkrétního uživatele.

        Průběh operace:
        - Ověří, zda aktuální uživatel nenahlašuje sám sebe.
        - Vyhledá uživatele, na kterého je hlášení podáváno.
        - Pokud je zadáno `game_id`, ověří, zda daná hra existuje.
        - Pokud je zadáno `message_id`, ověří, zda daná zpráva existuje.
        - Vytvoří nové hlášení obsahující typ přestupku, důvod a případné
          propojení s konkrétní hrou nebo zprávou.
        - Uloží hlášení do databáze.

        Parametry:
        - `suspect_id` – UUID uživatele, na kterého je hlášení podáváno.
        - `type` – typ hlášení. Povolené hodnoty:
          - `cheating` – podvádění.
          - `spam` – spam.
          - `insult` – urážky.
          - `stalling` – úmyslné zdržování hry.
          - `other` – jiné nevhodné chování.
        - `game_id` – nepovinné UUID hry, které se hlášení týká.
        - `message_id` – nepovinné UUID konkrétní zprávy, které se hlášení týká.
        - `reason` – textový důvod hlášení.

        Podmínky:
        - Uživatel musí být přihlášen.
        - Uživatel nesmí podat hlášení sám na sebe.
        - Nahlášený uživatel musí existovat.
        - Pokud je zadáno `game_id`, příslušná hra musí existovat.
        - Pokud je zadáno `message_id`, příslušná zpráva musí existovat.
        - Typ hlášení musí odpovídat jedné z povolených hodnot.

        Možné chyby:
        - **400 Bad Request** – uživatel se pokusil nahlásit sám sebe.
        - **401 Unauthorized** – uživatel není přihlášen.
        - **404 Not Found** – nahlášený uživatel nebyl nalezen.
        - **404 Not Found** – zadaná hra nebyla nalezena.
        - **404 Not Found** – zadaná zpráva nebyla nalezena.
        - **422 Unprocessable Entity** – neplatná vstupní data, například
          nepovolený typ hlášení.
        """,
        "responses": {
            400: {"description": "Uživatel nemůže podat hlášení sám na sebe."},
            401: {"description": "Uživatel není přihlášen."},
            404: {"description": "Nahlášený uživatel, hra nebo zpráva nebyli nalezeni."},
            422: {"description": "Neplatná vstupní data."},
        },
    }
    reset_password = {
        "summary": "Zahájení procesu obnovení hesla",
        "description": """
        Zahájí proces obnovení hesla pro uživatelský účet na základě e-mailové adresy.

        Průběh operace:
        - Ověří, zda existuje uživatel se zadanou e-mailovou adresou.
        - Zkontroluje, zda již neprobíhá proces obnovení hesla.
        - Vygeneruje šestimístný ověřovací kód.
        - Uloží ověřovací kód do Redis úložiště s platností 10 minut.
        - Odešle ověřovací kód na zadanou e-mailovou adresu pomocí úlohy na pozadí.

        Parametry:
        - `email` – e-mailová adresa uživatele, který chce obnovit heslo.

        Podmínky:
        - Uživatel musí mít existující účet.
        - Pro jednu e-mailovou adresu může současně probíhat pouze jeden proces obnovení hesla.
        - Ověřovací kód je platný 10 minut.

        Návratová hodnota:
        - `message` – potvrzovací zpráva o odeslání ověřovacího kódu na e-mail.

        Možné chyby:
        - **400 Bad Request** – proces obnovení hesla již probíhá. Odpověď obsahuje počet sekund, po které je nutné počkat.
        - **404 Not Found** – uživatel se zadanou e-mailovou adresou nebyl nalezen.
        """,
        "responses": {
            400: {"description": "Proces obnovení hesla již probíhá."},
            404: {"description": "Uživatel nebyl nalezen."},
        },
    }

    verify_reset_password = {
        "summary": "Ověření kódu a obnovení hesla",
        "description": """
        Ověří platnost ověřovacího kódu a umožní uživateli nastavit nové heslo.

        Průběh operace:
        - Ověří, zda existuje uživatel se zadanou e-mailovou adresou.
        - Vyhledá uložený ověřovací kód v Redis úložišti.
        - Zkontroluje, zda ověřovací kód nevypršel.
        - Ověří, zda uživatel nepřekročil maximální počet neúspěšných pokusů.
        - Porovná zadaný kód s uloženým ověřovacím kódem.
        - V případě nesprávného kódu zvýší počet neúspěšných pokusů.
        - Zkontroluje, zda se nové heslo shoduje s potvrzením hesla.
        - Zahashuje nové heslo a uloží jej do databáze.
        - Po úspěšném obnovení hesla odstraní ověřovací kód z Redis úložiště.

        Parametry:
        - `email` – e-mailová adresa uživatele.
        - `code` – šestimístný ověřovací kód zaslaný na e-mail.
        - `new_password` – nové heslo uživatele (minimálně 5 znaků).
        - `confirm_password` – potvrzení nového hesla (minimálně 5 znaků).

        Podmínky:
        - Uživatel musí mít existující účet.
        - Ověřovací kód musí být platný a nesmí být starší než 10 minut.
        - Ověřovací kód musí obsahovat přesně 6 znaků.
        - Nové heslo a jeho potvrzení se musí shodovat.
        - Maximální počet neúspěšných pokusů o zadání kódu je 5.
        - Po překročení maximálního počtu neúspěšných pokusů je proces obnovení hesla zrušen.

        Návratová hodnota:
        - `message` – potvrzovací zpráva o úspěšném obnovení hesla.

        Možné chyby:
        - **400 Bad Request** – ověřovací kód nebyl nalezen, jeho platnost vypršela, kód je nesprávný nebo se hesla neshodují.
        - **404 Not Found** – uživatel se zadanou e-mailovou adresou nebyl nalezen.
        - **429 Too Many Requests** – uživatel překročil maximální počet neúspěšných pokusů o ověření kódu.
        - **422 Unprocessable Entity** – zadané údaje nesplňují validační podmínky.
        """,
        "responses": {
            400: {"description": "Ověřovací kód je neplatný, vypršel nebo se hesla neshodují."},
            404: {"description": "Uživatel nebyl nalezen."},
            429: {"description": "Byl překročen maximální počet neúspěšných pokusů."},
            422: {"description": "Zadané údaje nesplňují validační podmínky."},
        },
    }

