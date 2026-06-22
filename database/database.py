"""
database.py - Trimora databaseverbinding
Beheert alle MySQL-verbindingen en query-uitvoering.
"""

import mysql.connector
from mysql.connector import Error


class Database:
    """
    Singleton-achtige klasse voor het beheren van de MySQL-databaseverbinding.
    Biedt methoden voor verbinding, verbreken en query-uitvoering.
    """

    def __init__(self):
        self.connection = None
        self.host = "localhost"
        self.user = "root"
        self.password = ""        # Pas aan naar jouw MySQL-wachtwoord
        self.database = "trimora"

    def connect(self):
        """
        Maakt verbinding met de MySQL-database.
        Geeft True terug bij succes, False bij fout.
        """
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database
            )
            if self.connection.is_connected():
                return True
        except Error as e:
            print(f"[DB ERROR] Verbindingsfout: {e}")
            return False

    def disconnect(self):
        """Sluit de databaseverbinding."""
        if self.connection and self.connection.is_connected():
            self.connection.close()

    def execute_query(self, query, params=None):
        """
        Voert een INSERT/UPDATE/DELETE query uit.
        Geeft True terug bij succes, False bij fout.
        """
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f"[DB ERROR] Query mislukt: {e}")
            return False

    def fetch_all(self, query, params=None):
        """
        Voert een SELECT query uit en geeft alle rijen terug als lijst van dicts.
        """
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params or ())
            result = cursor.fetchall()
            cursor.close()
            return result
        except Error as e:
            print(f"[DB ERROR] Fetch all mislukt: {e}")
            return []

    def fetch_one(self, query, params=None):
        """
        Voert een SELECT query uit en geeft één rij terug als dict.
        """
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params or ())
            result = cursor.fetchone()
            cursor.close()
            return result
        except Error as e:
            print(f"[DB ERROR] Fetch one mislukt: {e}")
            return None
