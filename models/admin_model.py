"""
admin_model.py - Trimora adminmodel
Bevat databaselogica voor het admindashboard en gebruikersbeheer.
"""

import hashlib
from database.database import Database


class AdminModel:
    """Model voor admingerelateerde data en gebruikersbeheer."""

    def __init__(self):
        self.db = Database()

    def hash_password(self, password: str) -> str:
        """Hasht een wachtwoord met SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    # ── Dashboard statistieken ────────────────────────────────────────

    def get_statistieken(self) -> dict:
        """Haalt algemene platformstatistieken op."""
        self.db.connect()

        totaal_gebruikers = self.db.fetch_one("SELECT COUNT(*) AS aantal FROM users")
        totaal_kappers     = self.db.fetch_one("SELECT COUNT(*) AS aantal FROM kappers")
        totaal_klanten      = self.db.fetch_one("SELECT COUNT(*) AS aantal FROM klanten")
        totaal_afspraken    = self.db.fetch_one("SELECT COUNT(*) AS aantal FROM afspraken")

        afspraken_vandaag = self.db.fetch_one(
            """
            SELECT COUNT(*) AS aantal FROM afspraken
            WHERE DATE(datum) = CURDATE() AND status = 'Gepland'
            """
        )

        omzet_totaal = self.db.fetch_one(
            """
            SELECT COALESCE(SUM(d.prijs), 0) AS totaal
            FROM afspraken a
            JOIN diensten d ON a.dienst_id = d.dienst_id
            WHERE a.status = 'Voltooid'
            """
        )

        self.db.disconnect()

        return {
            "totaal_gebruikers": totaal_gebruikers["aantal"] if totaal_gebruikers else 0,
            "totaal_kappers":    totaal_kappers["aantal"] if totaal_kappers else 0,
            "totaal_klanten":    totaal_klanten["aantal"] if totaal_klanten else 0,
            "totaal_afspraken":  totaal_afspraken["aantal"] if totaal_afspraken else 0,
            "afspraken_vandaag": afspraken_vandaag["aantal"] if afspraken_vandaag else 0,
            "omzet_totaal":      float(omzet_totaal["totaal"]) if omzet_totaal else 0.0,
        }

    def get_recente_afspraken(self, limiet: int = 8) -> list:
        """Haalt de meest recente afspraken op (voor dashboard-overzicht)."""
        self.db.connect()
        result = self.db.fetch_all(
            """
            SELECT
                a.afspraak_id, a.datum, a.starttijd, a.status,
                uc.voornaam AS klant_voornaam, uc.achternaam AS klant_achternaam,
                uk.voornaam AS kapper_voornaam, uk.achternaam AS kapper_achternaam,
                d.naam AS dienst_naam
            FROM afspraken a
            JOIN klanten kl  ON a.klant_id  = kl.klant_id
            JOIN users uc    ON kl.user_id  = uc.user_id
            JOIN kappers kap ON a.kapper_id = kap.kapper_id
            JOIN users uk    ON kap.user_id = uk.user_id
            JOIN diensten d  ON a.dienst_id = d.dienst_id
            ORDER BY a.afspraak_id DESC
            LIMIT %s
            """,
            (limiet,)
        )
        self.db.disconnect()
        return result

    # ── Gebruikersbeheer (CRUD) ────────────────────────────────────────

    def get_alle_gebruikers(self, zoekterm: str = "", rol_filter: str = "") -> list:
        """Haalt alle gebruikers op, optioneel gefilterd op zoekterm en rol."""
        self.db.connect()

        query = """
            SELECT user_id, voornaam, achternaam, username, email, role, created_at
            FROM users
            WHERE 1=1
        """
        params = []

        if zoekterm:
            query += """
                AND (voornaam LIKE %s OR achternaam LIKE %s
                     OR username LIKE %s OR email LIKE %s)
            """
            zoek = f"%{zoekterm}%"
            params.extend([zoek, zoek, zoek, zoek])

        if rol_filter:
            query += " AND role = %s"
            params.append(rol_filter)

        query += " ORDER BY user_id ASC"

        result = self.db.fetch_all(query, tuple(params))
        self.db.disconnect()
        return result

    def get_gebruiker(self, user_id: int) -> dict:
        """Haalt één gebruiker op via ID."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT * FROM users WHERE user_id = %s", (user_id,)
        )
        self.db.disconnect()
        return result or {}

    def username_exists_behalve(self, username: str, user_id: int) -> bool:
        """Controleert of username al bestaat bij een ANDERE gebruiker."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT user_id FROM users WHERE username = %s AND user_id != %s",
            (username, user_id)
        )
        self.db.disconnect()
        return result is not None

    def email_exists_behalve(self, email: str, user_id: int) -> bool:
        """Controleert of email al bestaat bij een ANDERE gebruiker."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT user_id FROM users WHERE email = %s AND user_id != %s",
            (email, user_id)
        )
        self.db.disconnect()
        return result is not None

    def update_gebruiker(self, user_id: int, voornaam: str, achternaam: str,
                          username: str, email: str, nieuw_password: str = "") -> bool:
        """Werkt een gebruiker bij. Wachtwoord wordt enkel gewijzigd indien ingevuld."""
        self.db.connect()

        if nieuw_password:
            hashed = self.hash_password(nieuw_password)
            result = self.db.execute_query(
                """
                UPDATE users
                SET voornaam=%s, achternaam=%s, username=%s, email=%s, password=%s
                WHERE user_id=%s
                """,
                (voornaam, achternaam, username, email, hashed, user_id)
            )
        else:
            result = self.db.execute_query(
                """
                UPDATE users
                SET voornaam=%s, achternaam=%s, username=%s, email=%s
                WHERE user_id=%s
                """,
                (voornaam, achternaam, username, email, user_id)
            )

        self.db.disconnect()
        return result

    def verwijder_gebruiker(self, user_id: int) -> bool:
        """
        Verwijdert een gebruiker volledig (CASCADE verwijdert ook
        het bijbehorende klant- of kapperprofiel en hun afspraken).
        """
        self.db.connect()
        result = self.db.execute_query(
            "DELETE FROM users WHERE user_id = %s", (user_id,)
        )
        self.db.disconnect()
        return result

    def blokkeer_gebruiker(self, user_id: int) -> bool:
        """
        'Blokkeert' een gebruiker door de rol te markeren als geblokkeerd.
        We gebruiken hiervoor een prefix-truc op username zodat login niet
        meer matcht, zonder de structuur van de tabel te wijzigen.
        """
        self.db.connect()
        gebruiker = self.db.fetch_one(
            "SELECT username FROM users WHERE user_id = %s", (user_id,)
        )
        if not gebruiker:
            self.db.disconnect()
            return False

        huidige_username = gebruiker["username"]
        if huidige_username.startswith("GEBLOKKEERD_"):
            # Al geblokkeerd -> deblokkeren
            nieuwe_username = huidige_username.replace("GEBLOKKEERD_", "", 1)
        else:
            nieuwe_username = f"GEBLOKKEERD_{huidige_username}"

        result = self.db.execute_query(
            "UPDATE users SET username = %s WHERE user_id = %s",
            (nieuwe_username, user_id)
        )
        self.db.disconnect()
        return result

    def get_admin_user_id(self) -> int | None:
        """Haalt het user_id van de hoofdadmin op (om zelfverwijdering te voorkomen indien gewenst)."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT user_id FROM users WHERE role = 'admin' ORDER BY user_id ASC LIMIT 1"
        )
        self.db.disconnect()
        return result["user_id"] if result else None

    # ── Kappersbeheer (CRUD) ────────────────────────────────────────────

    def get_alle_kappers(self, zoekterm: str = "") -> list:
        """Haalt alle kappers op met hun gebruikersgegevens, optioneel gefilterd."""
        self.db.connect()

        query = """
            SELECT
                k.kapper_id, k.salon_naam, k.telefoon, k.adres, k.omschrijving,
                u.user_id, u.voornaam, u.achternaam, u.username, u.email
            FROM kappers k
            JOIN users u ON k.user_id = u.user_id
            WHERE 1=1
        """
        params = []

        if zoekterm:
            query += """
                AND (k.salon_naam LIKE %s OR k.adres LIKE %s
                     OR u.voornaam LIKE %s OR u.achternaam LIKE %s
                     OR u.username LIKE %s)
            """
            zoek = f"%{zoekterm}%"
            params.extend([zoek, zoek, zoek, zoek, zoek])

        query += " ORDER BY k.kapper_id ASC"

        result = self.db.fetch_all(query, tuple(params))
        self.db.disconnect()
        return result

    def get_kapper(self, kapper_id: int) -> dict:
        """Haalt één kapper op via ID met gebruikersgegevens."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                k.kapper_id, k.salon_naam, k.telefoon, k.adres, k.omschrijving,
                u.user_id, u.voornaam, u.achternaam, u.username, u.email
            FROM kappers k
            JOIN users u ON k.user_id = u.user_id
            WHERE k.kapper_id = %s
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        return result or {}

    def voeg_kapper_toe(self, voornaam: str, achternaam: str, username: str,
                       email: str, password: str, salon_naam: str, telefoon: str,
                       adres: str, omschrijving: str) -> tuple:
        """
        Voegt een nieuwe kapper toe.
        Geeft (succes, foutmelding) terug.
        """
        self.db.connect()

        # Controleer of username al bestaat
        if self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,)):
            self.db.disconnect()
            return False, "Gebruikersnaam is al in gebruik."

        # Controleer of email al bestaat
        if self.db.fetch_one("SELECT user_id FROM users WHERE email = %s", (email,)):
            self.db.disconnect()
            return False, "E-mailadres is al in gebruik."

        # Voeg user toe
        hashed = self.hash_password(password)
        user_result = self.db.execute_query(
            """
            INSERT INTO users (voornaam, achternaam, username, email, password, role)
            VALUES (%s, %s, %s, %s, %s, 'kapper')
            """,
            (voornaam, achternaam, username, email, hashed)
        )

        if not user_result:
            self.db.disconnect()
            return False, "Fout bij aanmaken gebruiker."

        # Haal user_id op
        user = self.db.fetch_one(
            "SELECT user_id FROM users WHERE username = %s", (username,)
        )
        if not user:
            self.db.disconnect()
            return False, "Fout bij ophalen user_id."

        # Voeg kapper profiel toe
        kapper_result = self.db.execute_query(
            """
            INSERT INTO kappers (user_id, salon_naam, telefoon, adres, omschrijving)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (user["user_id"], salon_naam, telefoon, adres, omschrijving)
        )

        self.db.disconnect()
        if kapper_result:
            return True, None
        return False, "Fout bij aanmaken kapperprofiel."

    def wijzig_kapper(self, kapper_id: int, voornaam: str, achternaam: str,
                      username: str, email: str, salon_naam: str, telefoon: str,
                      adres: str, omschrijving: str, nieuw_password: str = "") -> bool:
        """Werkt een kapper bij. Wachtwoord wordt enkel gewijzigd indien ingevuld."""
        self.db.connect()

        # Haal user_id op
        kapper = self.db.fetch_one(
            "SELECT user_id FROM kappers WHERE kapper_id = %s", (kapper_id,)
        )
        if not kapper:
            self.db.disconnect()
            return False

        user_id = kapper["user_id"]

        # Update user
        if nieuw_password:
            hashed = self.hash_password(nieuw_password)
            user_result = self.db.execute_query(
                """
                UPDATE users
                SET voornaam=%s, achternaam=%s, username=%s, email=%s, password=%s
                WHERE user_id=%s
                """,
                (voornaam, achternaam, username, email, hashed, user_id)
            )
        else:
            user_result = self.db.execute_query(
                """
                UPDATE users
                SET voornaam=%s, achternaam=%s, username=%s, email=%s
                WHERE user_id=%s
                """,
                (voornaam, achternaam, username, email, user_id)
            )

        # Update kapper profiel
        kapper_result = self.db.execute_query(
            """
            UPDATE kappers
            SET salon_naam=%s, telefoon=%s, adres=%s, omschrijving=%s
            WHERE kapper_id=%s
            """,
            (salon_naam, telefoon, adres, omschrijving, kapper_id)
        )

        self.db.disconnect()
        return user_result and kapper_result

    def verwijder_kapper(self, kapper_id: int) -> bool:
        """
        Verwijdert een kapper (CASCADE verwijdert ook de user en alle gerelateerde data).
        """
        self.db.connect()

        # Haal user_id op
        kapper = self.db.fetch_one(
            "SELECT user_id FROM kappers WHERE kapper_id = %s", (kapper_id,)
        )
        if not kapper:
            self.db.disconnect()
            return False

        # Verwijder user (CASCADE verwijdert kapper, diensten, beschikbaarheid, afspraken)
        result = self.db.execute_query(
            "DELETE FROM users WHERE user_id = %s", (kapper["user_id"],)
        )

        self.db.disconnect()
        return result

    # ── Klantenbeheer (CRUD) ───────────────────────────────────────────────

    def get_alle_klanten(self, zoekterm: str = "") -> list:
        """Haalt alle klanten op met hun gebruikersgegevens, optioneel gefilterd."""
        self.db.connect()

        query = """
            SELECT
                k.klant_id, k.telefoon,
                u.user_id, u.voornaam, u.achternaam, u.username, u.email, u.created_at
            FROM klanten k
            JOIN users u ON k.user_id = u.user_id
            WHERE 1=1
        """
        params = []

        if zoekterm:
            query += """
                AND (u.voornaam LIKE %s OR u.achternaam LIKE %s
                     OR u.username LIKE %s OR u.email LIKE %s
                     OR k.telefoon LIKE %s)
            """
            zoek = f"%{zoekterm}%"
            params.extend([zoek, zoek, zoek, zoek, zoek])

        query += " ORDER BY k.klant_id ASC"

        result = self.db.fetch_all(query, tuple(params))
        self.db.disconnect()
        return result

    def get_klant(self, klant_id: int) -> dict:
        """Haalt één klant op via ID met gebruikersgegevens."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                k.klant_id, k.telefoon,
                u.user_id, u.voornaam, u.achternaam, u.username, u.email
            FROM klanten k
            JOIN users u ON k.user_id = u.user_id
            WHERE k.klant_id = %s
            """,
            (klant_id,)
        )
        self.db.disconnect()
        return result or {}

    def voeg_klant_toe(self, voornaam: str, achternaam: str, username: str,
                      email: str, password: str, telefoon: str = "") -> tuple:
        """
        Voegt een nieuwe klant toe.
        Geeft (succes, foutmelding) terug.
        """
        self.db.connect()

        # Controleer of username al bestaat
        if self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,)):
            self.db.disconnect()
            return False, "Gebruikersnaam is al in gebruik."

        # Controleer of email al bestaat
        if self.db.fetch_one("SELECT user_id FROM users WHERE email = %s", (email,)):
            self.db.disconnect()
            return False, "E-mailadres is al in gebruik."

        # Voeg user toe
        hashed = self.hash_password(password)
        user_result = self.db.execute_query(
            """
            INSERT INTO users (voornaam, achternaam, username, email, password, role)
            VALUES (%s, %s, %s, %s, %s, 'klant')
            """,
            (voornaam, achternaam, username, email, hashed)
        )

        if not user_result:
            self.db.disconnect()
            return False, "Fout bij aanmaken gebruiker."

        # Haal user_id op
        user = self.db.fetch_one(
            "SELECT user_id FROM users WHERE username = %s", (username,)
        )
        if not user:
            self.db.disconnect()
            return False, "Fout bij ophalen user_id."

        # Voeg klant profiel toe
        klant_result = self.db.execute_query(
            """
            INSERT INTO klanten (user_id, telefoon)
            VALUES (%s, %s)
            """,
            (user["user_id"], telefoon)
        )

        self.db.disconnect()
        if klant_result:
            return True, None
        return False, "Fout bij aanmaken klantprofiel."

    def wijzig_klant(self, klant_id: int, voornaam: str, achternaam: str,
                     username: str, email: str, telefoon: str,
                     nieuw_password: str = "") -> bool:
        """Werkt een klant bij. Wachtwoord wordt enkel gewijzigd indien ingevuld."""
        self.db.connect()

        # Haal user_id op
        klant = self.db.fetch_one(
            "SELECT user_id FROM klanten WHERE klant_id = %s", (klant_id,)
        )
        if not klant:
            self.db.disconnect()
            return False

        user_id = klant["user_id"]

        # Update user
        if nieuw_password:
            hashed = self.hash_password(nieuw_password)
            user_result = self.db.execute_query(
                """
                UPDATE users
                SET voornaam=%s, achternaam=%s, username=%s, email=%s, password=%s
                WHERE user_id=%s
                """,
                (voornaam, achternaam, username, email, hashed, user_id)
            )
        else:
            user_result = self.db.execute_query(
                """
                UPDATE users
                SET voornaam=%s, achternaam=%s, username=%s, email=%s
                WHERE user_id=%s
                """,
                (voornaam, achternaam, username, email, user_id)
            )

        # Update klant profiel
        klant_result = self.db.execute_query(
            """
            UPDATE klanten
            SET telefoon=%s
            WHERE klant_id=%s
            """,
            (telefoon, klant_id)
        )

        self.db.disconnect()
        return user_result and klant_result

    def verwijder_klant(self, klant_id: int) -> bool:
        """
        Verwijdert een klant (CASCADE verwijdert ook de user en alle gerelateerde data).
        """
        self.db.connect()

        # Haal user_id op
        klant = self.db.fetch_one(
            "SELECT user_id FROM klanten WHERE klant_id = %s", (klant_id,)
        )
        if not klant:
            self.db.disconnect()
            return False

        # Verwijder user (CASCADE verwijdert klant en afspraken)
        result = self.db.execute_query(
            "DELETE FROM users WHERE user_id = %s", (klant["user_id"],)
        )

        self.db.disconnect()
        return result

    # ── Afsprakenbeheer ─────────────────────────────────────────────────────

    def get_alle_afspraken(self, zoekterm: str = "", status_filter: str = "",
                          kapper_filter: str = "") -> list:
        """Haalt alle afspraken op met filters."""
        self.db.connect()

        query = """
            SELECT
                a.afspraak_id, a.datum, a.starttijd, a.eindtijd, a.status,
                kl.klant_id, uc.voornaam AS klant_voornaam, uc.achternaam AS klant_achternaam,
                k.kapper_id, uk.voornaam AS kapper_voornaam, uk.achternaam AS kapper_achternaam,
                k.salon_naam,
                d.dienst_id, d.naam AS dienst_naam, d.prijs
            FROM afspraken a
            LEFT JOIN klanten kl ON a.klant_id = kl.klant_id
            LEFT JOIN users uc ON kl.user_id = uc.user_id
            LEFT JOIN kappers k ON a.kapper_id = k.kapper_id
            LEFT JOIN users uk ON k.user_id = uk.user_id
            LEFT JOIN diensten d ON a.dienst_id = d.dienst_id
            WHERE 1=1
        """
        params = []

        if zoekterm:
            query += """
                AND (uc.voornaam LIKE %s OR uc.achternaam LIKE %s
                     OR uk.voornaam LIKE %s OR uk.achternaam LIKE %s
                     OR k.salon_naam LIKE %s OR d.naam LIKE %s)
            """
            zoek = f"%{zoekterm}%"
            params.extend([zoek, zoek, zoek, zoek, zoek, zoek])

        if status_filter:
            query += " AND a.status = %s"
            params.append(status_filter)

        if kapper_filter:
            query += " AND a.kapper_id = %s"
            params.append(int(kapper_filter) if kapper_filter else "")

        query += " ORDER BY a.datum DESC, a.starttijd DESC"

        result = self.db.fetch_all(query, tuple(params))
        self.db.disconnect()
        return result

    def get_afspraak(self, afspraak_id: int) -> dict:
        """Haalt één afspraak op via ID."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                a.afspraak_id, a.datum, a.starttijd, a.eindtijd, a.status,
                kl.klant_id, uc.voornaam AS klant_voornaam, uc.achternaam AS klant_achternaam,
                k.kapper_id, uk.voornaam AS kapper_voornaam, uk.achternaam AS kapper_achternaam,
                k.salon_naam,
                d.dienst_id, d.naam AS dienst_naam, d.prijs
            FROM afspraken a
            LEFT JOIN klanten kl ON a.klant_id = kl.klant_id
            LEFT JOIN users uc ON kl.user_id = uc.user_id
            LEFT JOIN kappers k ON a.kapper_id = k.kapper_id
            LEFT JOIN users uk ON k.user_id = uk.user_id
            LEFT JOIN diensten d ON a.dienst_id = d.dienst_id
            WHERE a.afspraak_id = %s
            """,
            (afspraak_id,)
        )
        self.db.disconnect()
        return result or {}

    def annuleer_afspraak(self, afspraak_id: int) -> bool:
        """Zet de status van een afspraak op 'Geannuleerd'."""
        self.db.connect()
        result = self.db.execute_query(
            """
            UPDATE afspraken
            SET status = 'Geannuleerd'
            WHERE afspraak_id = %s AND status = 'Gepland'
            """,
            (afspraak_id,)
        )
        self.db.disconnect()
        return result

    def verwijder_afspraak(self, afspraak_id: int) -> bool:
        """Verwijdert een afspraak."""
        self.db.connect()
        result = self.db.execute_query(
            "DELETE FROM afspraken WHERE afspraak_id = %s",
            (afspraak_id,)
        )
        self.db.disconnect()
        return result

    # ── Rapportage ─────────────────────────────────────────────────────────

    def get_uitgebreide_rapportage(self, kapper_filter: str = "") -> dict:
        """Haalt uitgebreide rapportagegegevens op, optioneel gefilterd op kapper."""
        self.db.connect()

        # Aantal klanten
        totaal_klanten = self.db.fetch_one(
            "SELECT COUNT(*) AS aantal FROM klanten"
        )

        # Aantal kappers
        totaal_kappers = self.db.fetch_one(
            "SELECT COUNT(*) AS aantal FROM kappers"
        )

        # Aantal afspraken per status
        status_query = "SELECT status, COUNT(*) AS aantal FROM afspraken"
        status_params = []
        if kapper_filter:
            status_query += " WHERE kapper_id = %s"
            status_params.append(int(kapper_filter))
        status_query += " GROUP BY status"
        afspraken_per_status = self.db.fetch_all(status_query, tuple(status_params))

        # Omzet per kapper (alleen voltooide afspraken)
        omzet_query = """
            SELECT
                k.kapper_id,
                k.salon_naam,
                uk.voornaam AS kapper_voornaam,
                uk.achternaam AS kapper_achternaam,
                COUNT(a.afspraak_id) AS aantal_afspraken,
                COALESCE(SUM(d.prijs), 0) AS totaal_omzet
            FROM kappers k
            JOIN users uk ON k.user_id = uk.user_id
            LEFT JOIN afspraken a ON k.kapper_id = a.kapper_id AND a.status = 'Voltooid'
            LEFT JOIN diensten d ON a.dienst_id = d.dienst_id
        """
        omzet_params = []
        if kapper_filter:
            omzet_query += " WHERE k.kapper_id = %s"
            omzet_params.append(int(kapper_filter))
        omzet_query += " GROUP BY k.kapper_id, k.salon_naam, uk.voornaam, uk.achternaam ORDER BY totaal_omzet DESC"
        omzet_per_kapper = self.db.fetch_all(omzet_query, tuple(omzet_params))

        # Populairste diensten
        diensten_query = """
            SELECT
                d.dienst_id,
                d.naam,
                COUNT(a.afspraak_id) AS aantal_boekingen,
                COALESCE(SUM(d.prijs), 0) AS totaal_omzet
            FROM diensten d
            LEFT JOIN afspraken a ON d.dienst_id = a.dienst_id
        """
        diensten_params = []
        if kapper_filter:
            diensten_query += " LEFT JOIN kappers k ON d.kapper_id = k.kapper_id WHERE k.kapper_id = %s"
            diensten_params.append(int(kapper_filter))
        diensten_query += " GROUP BY d.dienst_id, d.naam ORDER BY aantal_boekingen DESC LIMIT 10"
        populaire_diensten = self.db.fetch_all(diensten_query, tuple(diensten_params))

        # Afspraken per maand (laatste 12 maanden)
        maand_query = """
            SELECT
                DATE_FORMAT(datum, '%Y-%m') AS maand,
                COUNT(*) AS aantal,
                SUM(CASE WHEN status = 'Voltooid' THEN 1 ELSE 0 END) AS voltooid,
                SUM(CASE WHEN status = 'Geannuleerd' THEN 1 ELSE 0 END) AS geannuleerd
            FROM afspraken
            WHERE datum >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
        """
        maand_params = []
        if kapper_filter:
            maand_query += " AND kapper_id = %s"
            maand_params.append(int(kapper_filter))
        maand_query += " GROUP BY DATE_FORMAT(datum, '%Y-%m') ORDER BY maand DESC"
        afspraken_per_maand = self.db.fetch_all(maand_query, tuple(maand_params))

        # Aantal klanten per kapper (als gefilterd)
        klanten_per_kapper = None
        if kapper_filter:
            klanten_per_kapper = self.db.fetch_all(
                """
                SELECT
                    COUNT(DISTINCT a.klant_id) AS aantal_klanten
                FROM afspraken a
                WHERE a.kapper_id = %s
                """,
                (int(kapper_filter),)
            )

        self.db.disconnect()

        rapportage = {
            "totaal_klanten": totaal_klanten["aantal"] if totaal_klanten else 0,
            "totaal_kappers": totaal_kappers["aantal"] if totaal_kappers else 0,
            "afspraken_per_status": afspraken_per_status,
            "omzet_per_kapper": omzet_per_kapper,
            "populaire_diensten": populaire_diensten,
            "afspraken_per_maand": afspraken_per_maand,
        }

        if kapper_filter and klanten_per_kapper:
            rapportage["aantal_klanten_kapper"] = klanten_per_kapper[0]["aantal_klanten"] if klanten_per_kapper else 0

        return rapportage
