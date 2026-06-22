"""
klant_model.py - Trimora klantmodel
Bevat alle databaselogica voor het klantdashboard.
"""

from database.database import Database


class KlantModel:
    """
    Model voor klantgerelateerde data.
    Haalt afspraken, profiel en statistieken op uit de database.
    """

    def __init__(self):
        self.db = Database()

    def get_klant_info(self, user_id: int) -> dict:
        """Haalt het klantprofiel op via user_id."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT k.klant_id, k.telefoon,
                   u.voornaam, u.achternaam, u.email, u.username
            FROM klanten k
            JOIN users u ON k.user_id = u.user_id
            WHERE k.user_id = %s
            """,
            (user_id,)
        )
        self.db.disconnect()
        return result or {}

    def get_afspraken(self, user_id: int) -> list:
        """
        Haalt alle afspraken op van een klant, inclusief kapper- en dienstvinfo.
        """
        self.db.connect()
        result = self.db.fetch_all(
            """
            SELECT
                a.afspraak_id,
                a.datum,
                a.starttijd,
                a.eindtijd,
                a.status,
                u.voornaam AS kapper_voornaam,
                u.achternaam AS kapper_achternaam,
                kap.salon_naam,
                d.naam AS dienst_naam,
                d.prijs
            FROM afspraken a
            JOIN klanten k   ON a.klant_id  = k.klant_id
            JOIN kappers kap ON a.kapper_id = kap.kapper_id
            JOIN users u     ON kap.user_id = u.user_id
            JOIN diensten d  ON a.dienst_id = d.dienst_id
            WHERE k.user_id = %s
            ORDER BY a.datum DESC, a.starttijd DESC
            """,
            (user_id,)
        )
        self.db.disconnect()
        return result

    def get_volgende_afspraak(self, user_id: int) -> dict:
        """Haalt de eerstvolgende geplande afspraak op."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                a.datum,
                a.starttijd,
                u.voornaam AS kapper_voornaam,
                u.achternaam AS kapper_achternaam,
                kap.salon_naam,
                d.naam AS dienst_naam
            FROM afspraken a
            JOIN klanten k   ON a.klant_id  = k.klant_id
            JOIN kappers kap ON a.kapper_id = kap.kapper_id
            JOIN users u     ON kap.user_id = u.user_id
            JOIN diensten d  ON a.dienst_id = d.dienst_id
            WHERE k.user_id = %s
              AND a.status = 'Gepland'
              AND a.datum >= CURDATE()
            ORDER BY a.datum ASC, a.starttijd ASC
            LIMIT 1
            """,
            (user_id,)
        )
        self.db.disconnect()
        return result or {}

    def get_statistieken(self, user_id: int) -> dict:
        """Haalt statistieken op: totaal, gepland, voltooid, geannuleerd."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                COUNT(*) AS totaal,
                SUM(CASE WHEN a.status = 'Gepland'     THEN 1 ELSE 0 END) AS gepland,
                SUM(CASE WHEN a.status = 'Voltooid'    THEN 1 ELSE 0 END) AS voltooid,
                SUM(CASE WHEN a.status = 'Geannuleerd' THEN 1 ELSE 0 END) AS geannuleerd
            FROM afspraken a
            JOIN klanten k ON a.klant_id = k.klant_id
            WHERE k.user_id = %s
            """,
            (user_id,)
        )
        self.db.disconnect()
        return result or {"totaal": 0, "gepland": 0, "voltooid": 0, "geannuleerd": 0}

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

    def update_profiel(self, klant_id: int, telefoon: str, voornaam: str = None,
                       achternaam: str = None, email: str = None) -> bool:
        """Werkt het klantprofiel bij."""
        self.db.connect()

        # Update klanten tabel
        result = self.db.execute_query(
            "UPDATE klanten SET telefoon = %s WHERE klant_id = %s",
            (telefoon, klant_id)
        )

        # Update users tabel indien nieuwe waarden zijn opgegeven
        if voornaam or achternaam or email:
            update_fields = []
            params = []
            if voornaam:
                update_fields.append("voornaam = %s")
                params.append(voornaam)
            if achternaam:
                update_fields.append("achternaam = %s")
                params.append(achternaam)
            if email:
                update_fields.append("email = %s")
                params.append(email)

            if update_fields:
                params.append(klant_id)
                query = f"""
                    UPDATE users
                    SET {', '.join(update_fields)}
                    WHERE user_id = (SELECT user_id FROM klanten WHERE klant_id = %s)
                """
                result = self.db.execute_query(query, tuple(params))

        self.db.disconnect()
        return result
