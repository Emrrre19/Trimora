"""
kapper_model.py - Trimora kappermodel
Bevat alle databaselogica voor het kapperdashboard.
"""

from database.database import Database


class KapperModel:
    """Model voor kappergerelateerde data."""

    def __init__(self):
        self.db = Database()

    def get_kapper_info(self, user_id: int) -> dict:
        """Haalt het kapperprofiel op via user_id."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT k.kapper_id, k.salon_naam, k.telefoon, k.adres, k.omschrijving,
                   u.voornaam, u.achternaam, u.email, u.username
            FROM kappers k
            JOIN users u ON k.user_id = u.user_id
            WHERE k.user_id = %s
            """,
            (user_id,)
        )
        self.db.disconnect()
        return result or {}

    def get_statistieken(self, kapper_id: int) -> dict:
        """Haalt dashboardstatistieken op voor de kapper."""
        self.db.connect()
        result = self.db.fetch_one(
            """
            SELECT
                COUNT(*)                                                        AS totaal,
                SUM(CASE WHEN status = 'Gepland'     THEN 1 ELSE 0 END)        AS gepland,
                SUM(CASE WHEN status = 'Voltooid'    THEN 1 ELSE 0 END)        AS voltooid,
                SUM(CASE WHEN status = 'Geannuleerd' THEN 1 ELSE 0 END)        AS geannuleerd,
                SUM(CASE WHEN DATE(datum) = CURDATE() AND status = 'Gepland'
                         THEN 1 ELSE 0 END)                                    AS vandaag,
                SUM(CASE WHEN YEARWEEK(datum, 1) = YEARWEEK(CURDATE(), 1)
                              AND status = 'Gepland'
                         THEN 1 ELSE 0 END)                                    AS deze_week,
                COUNT(DISTINCT klant_id)                                        AS unieke_klanten
            FROM afspraken
            WHERE kapper_id = %s
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        return result or {}

    def get_profiel_statistieken(self, kapper_id: int) -> dict:
        """Haalt statistieken op voor het kapperprofiel (omzet, klantenbezoeken)."""
        self.db.connect()

        # Totale omzet (alleen voltooide afspraken)
        omzet = self.db.fetch_one(
            """
            SELECT COALESCE(SUM(d.prijs), 0) AS totaal_omzet
            FROM afspraken a
            JOIN diensten d ON a.dienst_id = d.dienst_id
            WHERE a.kapper_id = %s AND a.status = 'Voltooid'
            """,
            (kapper_id,)
        )

        # Aantal klantenbezoeken (totaal aantal afspraken)
        bezoeken = self.db.fetch_one(
            """
            SELECT COUNT(*) AS totaal_bezoeken
            FROM afspraken
            WHERE kapper_id = %s
            """,
            (kapper_id,)
        )

        # Unieke klanten
        unieke_klanten = self.db.fetch_one(
            """
            SELECT COUNT(DISTINCT klant_id) AS unieke_klanten
            FROM afspraken
            WHERE kapper_id = %s
            """,
            (kapper_id,)
        )

        self.db.disconnect()

        return {
            "totaal_omzet": omzet["totaal_omzet"] if omzet else 0,
            "totaal_bezoeken": bezoeken["totaal_bezoeken"] if bezoeken else 0,
            "unieke_klanten": unieke_klanten["unieke_klanten"] if unieke_klanten else 0,
        }

    def get_afspraken(self, kapper_id: int) -> list:
        """Haalt alle afspraken op van de kapper."""
        self.db.connect()
        result = self.db.fetch_all(
            """
            SELECT
                a.afspraak_id, a.datum, a.starttijd, a.eindtijd, a.status,
                u.voornaam AS klant_voornaam, u.achternaam AS klant_achternaam,
                d.naam AS dienst_naam, d.prijs
            FROM afspraken a
            JOIN klanten k  ON a.klant_id  = k.klant_id
            JOIN users u    ON k.user_id   = u.user_id
            JOIN diensten d ON a.dienst_id = d.dienst_id
            WHERE a.kapper_id = %s
            ORDER BY a.datum DESC, a.starttijd DESC
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        
        # Converteer timedelta naar string voor JSON serializatie
        for afspraak in result:
            if hasattr(afspraak['starttijd'], 'total_seconds'):
                afspraak['starttijd'] = str(afspraak['starttijd'])
            if hasattr(afspraak['eindtijd'], 'total_seconds'):
                afspraak['eindtijd'] = str(afspraak['eindtijd'])
            # Converteer datum naar string als het een date object is
            if hasattr(afspraak['datum'], 'isoformat'):
                afspraak['datum'] = afspraak['datum'].isoformat()
            # Converteer prijs naar float als het een Decimal is
            if hasattr(afspraak['prijs'], '__float__'):
                afspraak['prijs'] = float(afspraak['prijs'])
        
        return result

    def get_afspraken_vandaag(self, kapper_id: int) -> list:
        """Haalt afspraken van vandaag op."""
        self.db.connect()
        result = self.db.fetch_all(
            """
            SELECT
                a.afspraak_id, a.starttijd, a.eindtijd, a.status,
                u.voornaam AS klant_voornaam, u.achternaam AS klant_achternaam,
                d.naam AS dienst_naam
            FROM afspraken a
            JOIN klanten k  ON a.klant_id  = k.klant_id
            JOIN users u    ON k.user_id   = u.user_id
            JOIN diensten d ON a.dienst_id = d.dienst_id
            WHERE a.kapper_id = %s AND DATE(a.datum) = CURDATE()
            ORDER BY a.starttijd ASC
            """,
            (kapper_id,)
        )
        self.db.disconnect()
        
        # Converteer timedelta naar string voor JSON serializatie
        for afspraak in result:
            if hasattr(afspraak['starttijd'], 'total_seconds'):
                afspraak['starttijd'] = str(afspraak['starttijd'])
            if hasattr(afspraak['eindtijd'], 'total_seconds'):
                afspraak['eindtijd'] = str(afspraak['eindtijd'])
        
        return result

    # ── Diensten ───────────────────────────────────────────────────────

    def get_diensten(self, kapper_id: int) -> list:
        """Haalt alle diensten op van de kapper."""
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

    def voeg_dienst_toe(self, kapper_id: int, naam: str, beschrijving: str,
                         duur: int, prijs: float) -> bool:
        """Voegt een nieuwe dienst toe."""
        self.db.connect()
        result = self.db.execute_query(
            """
            INSERT INTO diensten (kapper_id, naam, beschrijving, duur_minuten, prijs)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (kapper_id, naam, beschrijving, duur, prijs)
        )
        self.db.disconnect()
        return result

    def wijzig_dienst(self, dienst_id: int, naam: str, beschrijving: str,
                       duur: int, prijs: float) -> bool:
        """Wijzigt een bestaande dienst."""
        self.db.connect()
        result = self.db.execute_query(
            """
            UPDATE diensten
            SET naam=%s, beschrijving=%s, duur_minuten=%s, prijs=%s
            WHERE dienst_id=%s
            """,
            (naam, beschrijving, duur, prijs, dienst_id)
        )
        self.db.disconnect()
        return result

    def verwijder_dienst(self, dienst_id: int) -> bool:
        """Verwijdert een dienst."""
        self.db.connect()
        result = self.db.execute_query(
            "DELETE FROM diensten WHERE dienst_id = %s",
            (dienst_id,)
        )
        self.db.disconnect()
        return result

    def get_dienst(self, dienst_id: int) -> dict:
        """Haalt één dienst op."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT * FROM diensten WHERE dienst_id = %s", (dienst_id,)
        )
        self.db.disconnect()
        return result or {}

    # ── Beschikbaarheid ────────────────────────────────────────────────

    def get_beschikbaarheid(self, kapper_id: int) -> list:
        """Haalt toekomstige beschikbaarheid op."""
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

    def voeg_beschikbaarheid_toe(self, kapper_id: int, datum: str,
                                  starttijd: str, eindtijd: str) -> tuple:
        """Voegt een beschikbaarheidsblok toe."""
        # Controleer of eindtijd na starttijd is
        if eindtijd <= starttijd:
            return False, "Eindtijd moet na starttijd liggen."

        # Controleer overlapping
        self.db.connect()
        overlap = self.db.fetch_one(
            """
            SELECT COUNT(*) AS aantal FROM beschikbaarheid
            WHERE kapper_id = %s AND datum = %s
              AND starttijd < %s AND eindtijd > %s
            """,
            (kapper_id, datum, eindtijd, starttijd)
        )
        if overlap and overlap["aantal"] > 0:
            self.db.disconnect()
            return False, "Er is al een beschikbaarheidsblok op dit tijdstip."

        result = self.db.execute_query(
            """
            INSERT INTO beschikbaarheid (kapper_id, datum, starttijd, eindtijd)
            VALUES (%s, %s, %s, %s)
            """,
            (kapper_id, datum, starttijd, eindtijd)
        )
        self.db.disconnect()
        if result:
            return True, None
        return False, "Er is een fout opgetreden."

    def verwijder_beschikbaarheid(self, beschikbaarheid_id: int) -> bool:
        """Verwijdert een beschikbaarheidsblok."""
        self.db.connect()
        result = self.db.execute_query(
            "DELETE FROM beschikbaarheid WHERE beschikbaarheid_id = %s",
            (beschikbaarheid_id,)
        )
        self.db.disconnect()
        return result

    def voeg_herhalende_beschikbaarheid_toe(self, kapper_id: int, dagen: list,
                                             van_datum: str, tot_datum: str,
                                             starttijd: str, eindtijd: str) -> tuple:
        """
        Voegt beschikbaarheid toe voor meerdere weekdagen in een datumrange.
        dagen = lijst van weekdagnummers: 0=maandag ... 6=zondag
        Geeft (toegevoegd, overgeslagen, fout) terug.
        """
        from datetime import date, timedelta

        if eindtijd <= starttijd:
            return 0, 0, "Eindtijd moet na starttijd liggen."

        try:
            start = date.fromisoformat(van_datum)
            eind  = date.fromisoformat(tot_datum)
        except ValueError:
            return 0, 0, "Ongeldige datums."

        if eind < start:
            return 0, 0, "Einddatum moet na startdatum liggen."

        if not dagen:
            return 0, 0, "Selecteer minstens 1 dag."

        toegevoegd   = 0
        overgeslagen = 0
        huidige      = start

        self.db.connect()
        while huidige <= eind:
            if huidige.weekday() in dagen:
                datum_str = huidige.isoformat()

                overlap = self.db.fetch_one(
                    """
                    SELECT COUNT(*) AS aantal FROM beschikbaarheid
                    WHERE kapper_id = %s AND datum = %s
                      AND starttijd < %s AND eindtijd > %s
                    """,
                    (kapper_id, datum_str, eindtijd, starttijd)
                )

                if overlap and overlap["aantal"] > 0:
                    overgeslagen += 1
                else:
                    self.db.execute_query(
                        """
                        INSERT INTO beschikbaarheid
                            (kapper_id, datum, starttijd, eindtijd)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (kapper_id, datum_str, starttijd, eindtijd)
                    )
                    toegevoegd += 1

            huidige += timedelta(days=1)

        self.db.disconnect()
        return toegevoegd, overgeslagen, None

    # ── Profiel ────────────────────────────────────────────────────────

    def update_profiel(self, kapper_id: int, salon_naam: str, telefoon: str,
                        adres: str, omschrijving: str) -> bool:
        """Past het kapperprofiel aan."""
        self.db.connect()
        result = self.db.execute_query(
            """
            UPDATE kappers
            SET salon_naam=%s, telefoon=%s, adres=%s, omschrijving=%s
            WHERE kapper_id=%s
            """,
            (salon_naam, telefoon, adres, omschrijving, kapper_id)
        )
        self.db.disconnect()
        return result

    def zet_afspraak_status(self, afspraak_id: int, status: str) -> bool:
        """Wijzigt de status van een afspraak."""
        self.db.connect()
        result = self.db.execute_query(
            "UPDATE afspraken SET status=%s WHERE afspraak_id=%s",
            (status, afspraak_id)
        )
        self.db.disconnect()
        return result
