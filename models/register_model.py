"""
register_model.py - Trimora registratiemodel
Bevat logica voor het aanmaken van nieuwe gebruikers (klanten en kappers).
"""

import hashlib
import re
from database.database import Database


class RegisterModel:
    """
    Model voor gebruikersregistratie.
    Verantwoordelijk voor validatie en opslaan van nieuwe gebruikers.
    """

    def __init__(self):
        self.db = Database()

    def hash_password(self, password: str) -> str:
        """Hasht een wachtwoord met SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    def username_exists(self, username: str) -> bool:
        """Controleert of een gebruikersnaam al bestaat."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT user_id FROM users WHERE username = %s", (username,)
        )
        self.db.disconnect()
        return result is not None

    def email_exists(self, email: str) -> bool:
        """Controleert of een e-mailadres al bestaat."""
        self.db.connect()
        result = self.db.fetch_one(
            "SELECT user_id FROM users WHERE email = %s", (email,)
        )
        self.db.disconnect()
        return result is not None

    def is_strong_password(self, password: str) -> bool:
        """
        Controleert of het wachtwoord sterk genoeg is.
        Minimaal 8 tekens, 1 hoofdletter, 1 cijfer.
        """
        if len(password) < 8:
            return False
        if not re.search(r"[A-Z]", password):
            return False
        if not re.search(r"[0-9]", password):
            return False
        return True

    def register_klant(self, voornaam, achternaam, username, email, password, telefoon="") -> tuple:
        """
        Registreert een nieuwe klant.
        Geeft (True, None) bij succes of (False, foutmelding) bij fout.
        """
        self.db.connect()

        # Gebruiker aanmaken
        user_query = """
            INSERT INTO users (voornaam, achternaam, username, email, password, role)
            VALUES (%s, %s, %s, %s, %s, 'klant')
        """
        hashed = self.hash_password(password)
        succes = self.db.execute_query(user_query, (voornaam, achternaam, username, email, hashed))

        if not succes:
            self.db.disconnect()
            return False, "Er is een fout opgetreden bij het aanmaken van het account."

        # user_id ophalen
        user = self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,))
        if not user:
            self.db.disconnect()
            return False, "Gebruiker kon niet worden gevonden na registratie."

        # Klantprofiel aanmaken
        klant_query = "INSERT INTO klanten (user_id, telefoon) VALUES (%s, %s)"
        self.db.execute_query(klant_query, (user["user_id"], telefoon))

        self.db.disconnect()
        return True, None

    def register_kapper(self, voornaam, achternaam, username, email, password,
                        salon_naam, telefoon, adres, omschrijving) -> tuple:
        """
        Registreert een nieuwe kapper.
        Geeft (True, None) bij succes of (False, foutmelding) bij fout.
        """
        self.db.connect()

        # Gebruiker aanmaken
        user_query = """
            INSERT INTO users (voornaam, achternaam, username, email, password, role)
            VALUES (%s, %s, %s, %s, %s, 'kapper')
        """
        hashed = self.hash_password(password)
        succes = self.db.execute_query(user_query, (voornaam, achternaam, username, email, hashed))

        if not succes:
            self.db.disconnect()
            return False, "Er is een fout opgetreden bij het aanmaken van het account."

        # user_id ophalen
        user = self.db.fetch_one("SELECT user_id FROM users WHERE username = %s", (username,))
        if not user:
            self.db.disconnect()
            return False, "Gebruiker kon niet worden gevonden na registratie."

        # Kapperprofiel aanmaken
        kapper_query = """
            INSERT INTO kappers (user_id, salon_naam, telefoon, adres, omschrijving)
            VALUES (%s, %s, %s, %s, %s)
        """
        self.db.execute_query(kapper_query, (user["user_id"], salon_naam, telefoon, adres, omschrijving))

        self.db.disconnect()
        return True, None
