"""
auth_controller.py - Trimora authenticatie routes
Beheert login, logout en registratie via Flask blueprints.
"""

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from models.user_model import UserModel
from models.register_model import RegisterModel

auth_bp = Blueprint("auth", __name__)
user_model = UserModel()
register_model = RegisterModel()


# ── Login ──────────────────────────────────────────────────────────────

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Toont het loginscherm en verwerkt de loginpoging."""
    if "user_id" in session:
        return _stuur_naar_dashboard()

    fout = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            fout = "Vul alle velden in."
        else:
            user = user_model.login(username, password)
            if user:
                # Sessie opslaan
                session["user_id"]    = user["user_id"]
                session["voornaam"]   = user["voornaam"]
                session["achternaam"] = user["achternaam"]
                session["username"]   = user["username"]
                session["email"]      = user["email"]
                session["role"]       = user["role"]
                return _stuur_naar_dashboard()
            else:
                fout = "Ongeldige gebruikersnaam of wachtwoord."

    return render_template("login.html", fout=fout)


# ── Logout ─────────────────────────────────────────────────────────────

@auth_bp.route("/logout")
def logout():
    """Verwijdert de sessie en stuurt door naar login."""
    session.clear()
    flash("U bent uitgelogd.", "info")
    return redirect(url_for("auth.login"))


# ── Registratie ────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Toont het registratiescherm en verwerkt de registratie."""
    fout = None
    succes = None

    if request.method == "POST":
        rol           = request.form.get("rol", "klant")
        voornaam      = request.form.get("voornaam", "").strip()
        achternaam    = request.form.get("achternaam", "").strip()
        username      = request.form.get("username", "").strip()
        email         = request.form.get("email", "").strip()
        password      = request.form.get("password", "")
        herhaal       = request.form.get("herhaal_password", "")
        telefoon      = request.form.get("telefoon", "").strip()

        # Gemeenschappelijke validatie
        fout = _valideer(voornaam, achternaam, username, email, password, herhaal)

        if not fout:
            if rol == "klant":
                ok, fout = register_model.register_klant(
                    voornaam, achternaam, username, email, password, telefoon
                )
            else:
                salon_naam   = request.form.get("salon_naam", "").strip()
                kap_telefoon = request.form.get("kapper_telefoon", "").strip()
                adres        = request.form.get("adres", "").strip()
                omschrijving = request.form.get("omschrijving", "").strip()

                if not salon_naam:
                    fout = "Vul de salonnaam in."
                elif not adres:
                    fout = "Vul het adres in."
                else:
                    ok, fout = register_model.register_kapper(
                        voornaam, achternaam, username, email, password,
                        salon_naam, kap_telefoon, adres, omschrijving
                    )

        if not fout:
            succes = f"Welkom, {voornaam}! Uw account is aangemaakt. U kunt nu inloggen."

    return render_template("register.html", fout=fout, succes=succes)


# ── Hulpfuncties ───────────────────────────────────────────────────────

def _stuur_naar_dashboard():
    """Stuurt de gebruiker naar het juiste dashboard op basis van rol."""
    rol = session.get("role")
    if rol == "admin":
        return redirect(url_for("admin.dashboard"))
    elif rol == "kapper":
        return redirect(url_for("kapper.dashboard"))
    else:
        return redirect(url_for("klant.dashboard"))


def _valideer(voornaam, achternaam, username, email, password, herhaal) -> str | None:
    """Valideert de gemeenschappelijke registratievelden."""
    if not all([voornaam, achternaam, username, email, password, herhaal]):
        return "Vul alle verplichte velden in."
    if len(voornaam) < 2:
        return "Voornaam moet minstens 2 tekens bevatten."
    if len(username) < 3:
        return "Gebruikersnaam moet minstens 3 tekens bevatten."
    if "@" not in email or "." not in email:
        return "Voer een geldig e-mailadres in."
    if user_model.username_exists(username):
        return "Deze gebruikersnaam is al in gebruik."
    if user_model.email_exists(email):
        return "Dit e-mailadres is al geregistreerd."
    if password != herhaal:
        return "De wachtwoorden komen niet overeen."
    if not register_model.is_strong_password(password):
        return "Wachtwoord: min. 8 tekens, 1 hoofdletter en 1 cijfer."
    return None
