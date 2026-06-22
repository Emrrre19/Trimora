"""
user_model.py - Trimora gebruikersmodel
Bevat logica voor authenticatie en gebruikersbeheer.
"""

import hashlib
from database.database import Database


class UserModel:
    """
    Model voor gebruikersbeheer.
    Verantwoordelijk voor authenticatie en opvragen van gebruikersgegevens.
    """

    def __init__(self):
        self.db = Database()

    def hash_password(self, password: str) -> str:
        """Hasht een wachtwoord met SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    def login(self, username: str, password: str):
        """
        Controleert inloggegevens tegen de database.
        Geeft gebruikersdata terug als dict, of None als login mislukt.
        """
        self.db.connect()
        hashed = self.hash_password(password)
        query = """
            SELECT user_id, voornaam, achternaam, username, email, role
            FROM users
            WHERE username = %s AND password = %s
        """
        user = self.db.fetch_one(query, (username, hashed))
        self.db.disconnect()
        return user

    def username_exists(self, username: str) -> bool:
        """Controleert of een gebruikersnaam al bestaat."""
        self.db.connect()
        query = "SELECT user_id FROM users WHERE username = %s"
        result = self.db.fetch_one(query, (username,))
        self.db.disconnect()
        return result is not None

    def email_exists(self, email: str) -> bool:
        """Controleert of een e-mailadres al bestaat."""
        self.db.connect()
        query = "SELECT user_id FROM users WHERE email = %s"
        result = self.db.fetch_one(query, (email,))
        self.db.disconnect()
        return result is not None
