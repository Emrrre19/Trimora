"""
zoek_model.py - Trimora zoekmodel
Bevat alle databaselogica voor het zoeken van kappers,
bekijken van profielen, beschikbaarheid en boeken van afspraken.
"""

from database.database import Database


class ZoekModel:
    """Model voor het zoeken van kappers en boeken van afspraken."""

    def __init__(self):
        self.db = Database()

    def zoek_kappers(self, zoekterm: str = "") -> list:
        """
        Zoekt kappers op naam, salonnaam of adres.
        Geeft alle kappers terug als zoekterm leeg is.
        """
        self.db.connect()
        zoek = f"%{zoekterm}%"
        result = self.db.fetch_all(
            """
            SELECT
                k.kapper_id,
                k.salon_naam,
                k.telefoon,
                k.adres,
                k.omschrijving,
                u.voornaam,
                u.achternaam
            FROM kappers k
            JOIN users u ON k.user_id = u.user_id
            WHERE
                u.voornaam    LIKE %s OR
                u.achternaam  LIKE %s OR
                k.salon_naam  LIKE %s OR
                k.adres       LIKE %s
            ORDER BY k.salon_naam ASC
            """,
            (zoek, zoek, zoek, zoek)
        )
        self.db.disconnect()
        return result

    def get_kapper_profiel(self, kapper_id: int) -> dict:
        """Haalt het volledige profiel van een kapper op."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                k.kapper_id,
                k.salon_naam,
                k.telefoon,
                k.adres,
                k.omschrijving,
                u.voornaam,
                u.achternaam,
                u.email
            FROM kappers k
            JOIN users u ON k.user_id = u.user_id
            WHERE k.kapper_id = %s
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        return result or {}

    def get_diensten(self, kapper_id: int) -> list:
        """Haalt alle diensten op van een kapper."""
        self.db.connect()
        result = self.db.fetch_all(
            """
            SELECT dienst_id, naam, beschrijving, duur_minuten, prijs
            FROM diensten
            WHERE kapper_id = %s
            ORDER BY naam ASC
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        return result

    def get_beschikbaarheid(self, kapper_id: int) -> list:
        """Haalt toekomstige beschikbaarheid op van een kapper."""
        self.db.connect()
        result = self.db.fetch_all(
            """
            SELECT beschikbaarheid_id, datum, starttijd, eindtijd
            FROM beschikbaarheid
            WHERE kapper_id = %s AND datum >= CURDATE()
            ORDER BY datum ASC, starttijd ASC
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        return result

    def is_slot_beschikbaar(self, kapper_id: int, datum: str,
                             starttijd: str, eindtijd: str) -> bool:
        """
        Controleert of een tijdslot nog beschikbaar is
        (geen overlappende afspraken).
        """
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT COUNT(*) AS aantal
            FROM afspraken
            WHERE kapper_id = %s
              AND datum = %s
              AND status != 'Geannuleerd'
              AND starttijd < %s
              AND eindtijd > %s
            """,
            (kapper_id, datum, eindtijd, starttijd)
        )
        self.db.disconnect()
        return result["aantal"] == 0 if result else False

    def boek_afspraak(self, klant_id: int, kapper_id: int, dienst_id: int,
                       datum: str, starttijd: str, eindtijd: str) -> tuple:
        """
        Boekt een afspraak na beschikbaarheidscontrole.
        Geeft (True, None) bij succes of (False, foutmelding) bij fout.
        """
        # Beschikbaarheid controleren
        if not self.is_slot_beschikbaar(kapper_id, datum, starttijd, eindtijd):
            return False, "Dit tijdslot is niet meer beschikbaar."

        self.db.connect()
        succes = self.db.execute_query(
            """
            INSERT INTO afspraken
                (klant_id, kapper_id, dienst_id, datum, starttijd, eindtijd, status)
            VALUES (%s, %s, %s, %s, %s, %s, 'Gepland')
            """,
            (klant_id, kapper_id, dienst_id, datum, starttijd, eindtijd)
        )
        self.db.disconnect()

        if succes:
            return True, None
        return False, "Er is een fout opgetreden bij het boeken."

    def get_klant_id(self, user_id: int) -> int | None:
        """Haalt het klant_id op via user_id."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT klant_id FROM klanten WHERE user_id = %s", (user_id,)
        )
        self.db.disconnect()
        return result["klant_id"] if result else None
