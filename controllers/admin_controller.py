"""
admin_controller.py - Trimora admin routes
Flask blueprint voor het admindashboard en gebruikersbeheer.
"""

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from models.admin_model import AdminModel
from functools import wraps

admin_bp = Blueprint("admin", __name__)
admin_model = AdminModel()


def login_vereist(f):
    """Decorator: controleert of de gebruiker is ingelogd als admin."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "admin":
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


# ── Dashboard ──────────────────────────────────────────────────────────

@admin_bp.route("/dashboard")
@login_vereist
def dashboard():
    stats   = admin_model.get_statistieken()
    recente = admin_model.get_recente_afspraken()
    return render_template(
        "admin/dashboard.html",
        stats=stats, recente=recente
    )


# ── Gebruikersbeheer ───────────────────────────────────────────────────

@admin_bp.route("/gebruikers")
@login_vereist
def gebruikers():
    zoekterm   = request.args.get("zoekterm", "").strip()
    rol_filter = request.args.get("rol", "").strip()
    gebruikers = admin_model.get_alle_gebruikers(zoekterm, rol_filter)
    return render_template(
        "admin/gebruikers.html",
        gebruikers=gebruikers, zoekterm=zoekterm, rol_filter=rol_filter
    )


@admin_bp.route("/gebruikers/wijzigen/<int:user_id>", methods=["GET", "POST"])
@login_vereist
def gebruiker_wijzigen(user_id):
    gebruiker = admin_model.get_gebruiker(user_id)

    if not gebruiker:
        flash("Gebruiker niet gevonden.", "fout")
        return redirect(url_for("admin.gebruikers"))

    if request.method == "POST":
        voornaam   = request.form.get("voornaam", "").strip()
        achternaam = request.form.get("achternaam", "").strip()
        username   = request.form.get("username", "").strip()
        email      = request.form.get("email", "").strip()
        password   = request.form.get("password", "").strip()

        # Validatie
        if not all([voornaam, achternaam, username, email]):
            flash("Vul alle verplichte velden in.", "fout")
            return redirect(url_for("admin.gebruiker_wijzigen", user_id=user_id))

        if admin_model.username_exists_behalve(username, user_id):
            flash("Deze gebruikersnaam is al in gebruik door een andere gebruiker.", "fout")
            return redirect(url_for("admin.gebruiker_wijzigen", user_id=user_id))

        if admin_model.email_exists_behalve(email, user_id):
            flash("Dit e-mailadres is al in gebruik door een andere gebruiker.", "fout")
            return redirect(url_for("admin.gebruiker_wijzigen", user_id=user_id))

        if password and len(password) < 8:
            flash("Nieuw wachtwoord moet minstens 8 tekens bevatten.", "fout")
            return redirect(url_for("admin.gebruiker_wijzigen", user_id=user_id))

        succes = admin_model.update_gebruiker(
            user_id, voornaam, achternaam, username, email, password
        )

        if succes:
            flash(f"Gebruiker '{username}' succesvol bijgewerkt. ✅", "succes")
            return redirect(url_for("admin.gebruikers"))
        else:
            flash("Er is een fout opgetreden.", "fout")

    return render_template("admin/gebruiker_wijzigen.html", gebruiker=gebruiker)


@admin_bp.route("/gebruikers/verwijderen/<int:user_id>", methods=["POST"])
@login_vereist
def gebruiker_verwijderen(user_id):
    # Voorkom dat de admin zichzelf verwijdert
    if user_id == session.get("user_id"):
        flash("U kunt uw eigen account niet verwijderen.", "fout")
        return redirect(url_for("admin.gebruikers"))

    succes = admin_model.verwijder_gebruiker(user_id)
    if succes:
        flash("Gebruiker succesvol verwijderd.", "succes")
    else:
        flash("Verwijderen mislukt.", "fout")
    return redirect(url_for("admin.gebruikers"))


@admin_bp.route("/gebruikers/blokkeren/<int:user_id>", methods=["POST"])
@login_vereist
def gebruiker_blokkeren(user_id):
    # Voorkom dat de admin zichzelf blokkeert
    if user_id == session.get("user_id"):
        flash("U kunt uw eigen account niet blokkeren.", "fout")
        return redirect(url_for("admin.gebruikers"))

    succes = admin_model.blokkeer_gebruiker(user_id)
    if succes:
        flash("Status van gebruiker succesvol gewijzigd.", "succes")
    else:
        flash("Actie mislukt.", "fout")
    return redirect(url_for("admin.gebruikers"))


# ── Kappersbeheer ───────────────────────────────────────────────────────

@admin_bp.route("/kappers")
@login_vereist
def kappers():
    """Overzicht van alle kappers met zoekfunctie."""
    zoekterm = request.args.get("zoekterm", "").strip()
    kappers = admin_model.get_alle_kappers(zoekterm)
    return render_template(
        "admin/kappers.html",
        kappers=kappers, zoekterm=zoekterm
    )


@admin_bp.route("/kappers/toevoegen", methods=["GET", "POST"])
@login_vereist
def kapper_toevoegen():
    """Voegt een nieuwe kapper toe."""
    if request.method == "POST":
        voornaam      = request.form.get("voornaam", "").strip()
        achternaam    = request.form.get("achternaam", "").strip()
        username      = request.form.get("username", "").strip()
        email         = request.form.get("email", "").strip()
        password      = request.form.get("password", "")
        herhaal       = request.form.get("herhaal_password", "")
        salon_naam    = request.form.get("salon_naam", "").strip()
        telefoon      = request.form.get("telefoon", "").strip()
        adres         = request.form.get("adres", "").strip()
        omschrijving  = request.form.get("omschrijving", "").strip()

        # Validatie
        if not all([voornaam, achternaam, username, email, password, herhaal, salon_naam, adres]):
            flash("Vul alle verplichte velden in.", "fout")
            return redirect(url_for("admin.kapper_toevoegen"))

        if len(username) < 3:
            flash("Gebruikersnaam moet minstens 3 tekens bevatten.", "fout")
            return redirect(url_for("admin.kapper_toevoegen"))

        if "@" not in email or "." not in email:
            flash("Voer een geldig e-mailadres in.", "fout")
            return redirect(url_for("admin.kapper_toevoegen"))

        if password != herhaal:
            flash("De wachtwoorden komen niet overeen.", "fout")
            return redirect(url_for("admin.kapper_toevoegen"))

        if len(password) < 8:
            flash("Wachtwoord moet minstens 8 tekens bevatten.", "fout")
            return redirect(url_for("admin.kapper_toevoegen"))

        # Kapper toevoegen
        succes, fout = admin_model.voeg_kapper_toe(
            voornaam, achternaam, username, email, password,
            salon_naam, telefoon, adres, omschrijving
        )

        if succes:
            flash(f"Kapper '{salon_naam}' succesvol toegevoegd. ✅", "succes")
            return redirect(url_for("admin.kappers"))
        else:
            flash(fout, "fout")

    return render_template("admin/kapper_toevoegen.html")


@admin_bp.route("/kappers/wijzigen/<int:kapper_id>", methods=["GET", "POST"])
@login_vereist
def kapper_wijzigen(kapper_id):
    """Wijzigt een bestaande kapper."""
    kapper = admin_model.get_kapper(kapper_id)

    if not kapper:
        flash("Kapper niet gevonden.", "fout")
        return redirect(url_for("admin.kappers"))

    if request.method == "POST":
        voornaam      = request.form.get("voornaam", "").strip()
        achternaam    = request.form.get("achternaam", "").strip()
        username      = request.form.get("username", "").strip()
        email         = request.form.get("email", "").strip()
        nieuw_password = request.form.get("password", "").strip()
        salon_naam    = request.form.get("salon_naam", "").strip()
        telefoon      = request.form.get("telefoon", "").strip()
        adres         = request.form.get("adres", "").strip()
        omschrijving  = request.form.get("omschrijving", "").strip()

        # Validatie
        if not all([voornaam, achternaam, username, email, salon_naam, adres]):
            flash("Vul alle verplichte velden in.", "fout")
            return redirect(url_for("admin.kapper_wijzigen", kapper_id=kapper_id))

        if len(username) < 3:
            flash("Gebruikersnaam moet minstens 3 tekens bevatten.", "fout")
            return redirect(url_for("admin.kapper_wijzigen", kapper_id=kapper_id))

        if "@" not in email or "." not in email:
            flash("Voer een geldig e-mailadres in.", "fout")
            return redirect(url_for("admin.kapper_wijzigen", kapper_id=kapper_id))

        if nieuw_password and len(nieuw_password) < 8:
            flash("Nieuw wachtwoord moet minstens 8 tekens bevatten.", "fout")
            return redirect(url_for("admin.kapper_wijzigen", kapper_id=kapper_id))

        # Controleer of username al bestaat bij andere gebruiker
        if admin_model.username_exists_behalve(username, kapper["user_id"]):
            flash("Deze gebruikersnaam is al in gebruik door een andere gebruiker.", "fout")
            return redirect(url_for("admin.kapper_wijzigen", kapper_id=kapper_id))

        # Controleer of email al bestaat bij andere gebruiker
        if admin_model.email_exists_behalve(email, kapper["user_id"]):
            flash("Dit e-mailadres is al in gebruik door een andere gebruiker.", "fout")
            return redirect(url_for("admin.kapper_wijzigen", kapper_id=kapper_id))

        # Kapper wijzigen
        succes = admin_model.wijzig_kapper(
            kapper_id, voornaam, achternaam, username, email,
            salon_naam, telefoon, adres, omschrijving, nieuw_password
        )

        if succes:
            flash(f"Kapper '{salon_naam}' succesvol bijgewerkt. ✅", "succes")
            return redirect(url_for("admin.kappers"))
        else:
            flash("Er is een fout opgetreden.", "fout")

    return render_template("admin/kapper_wijzigen.html", kapper=kapper)


@admin_bp.route("/kappers/verwijderen/<int:kapper_id>", methods=["POST"])
@login_vereist
def kapper_verwijderen(kapper_id):
    """Verwijdert een kapper."""
    succes = admin_model.verwijder_kapper(kapper_id)
    if succes:
        flash("Kapper succesvol verwijderd.", "succes")
    else:
        flash("Verwijderen mislukt.", "fout")
    return redirect(url_for("admin.kappers"))


# ── Klantenbeheer ────────────────────────────────────────────────────────

@admin_bp.route("/klanten")
@login_vereist
def klanten():
    """Overzicht van alle klanten met zoekfunctie."""
    zoekterm = request.args.get("zoekterm", "").strip()
    klanten = admin_model.get_alle_klanten(zoekterm)
    return render_template(
        "admin/klanten.html",
        klanten=klanten, zoekterm=zoekterm
    )


@admin_bp.route("/klanten/toevoegen", methods=["GET", "POST"])
@login_vereist
def klant_toevoegen():
    """Voegt een nieuwe klant toe."""
    if request.method == "POST":
        voornaam      = request.form.get("voornaam", "").strip()
        achternaam    = request.form.get("achternaam", "").strip()
        username      = request.form.get("username", "").strip()
        email         = request.form.get("email", "").strip()
        password      = request.form.get("password", "")
        herhaal       = request.form.get("herhaal_password", "")
        telefoon      = request.form.get("telefoon", "").strip()

        # Validatie
        if not all([voornaam, achternaam, username, email, password, herhaal]):
            flash("Vul alle verplichte velden in.", "fout")
            return redirect(url_for("admin.klant_toevoegen"))

        if len(username) < 3:
            flash("Gebruikersnaam moet minstens 3 tekens bevatten.", "fout")
            return redirect(url_for("admin.klant_toevoegen"))

        if "@" not in email or "." not in email:
            flash("Voer een geldig e-mailadres in.", "fout")
            return redirect(url_for("admin.klant_toevoegen"))

        if password != herhaal:
            flash("De wachtwoorden komen niet overeen.", "fout")
            return redirect(url_for("admin.klant_toevoegen"))

        if len(password) < 8:
            flash("Wachtwoord moet minstens 8 tekens bevatten.", "fout")
            return redirect(url_for("admin.klant_toevoegen"))

        # Klant toevoegen
        succes, fout = admin_model.voeg_klant_toe(
            voornaam, achternaam, username, email, password, telefoon
        )

        if succes:
            flash(f"Klant '{voornaam} {achternaam}' succesvol toegevoegd. ✅", "succes")
            return redirect(url_for("admin.klanten"))
        else:
            flash(fout, "fout")

    return render_template("admin/klant_toevoegen.html")


@admin_bp.route("/klanten/wijzigen/<int:klant_id>", methods=["GET", "POST"])
@login_vereist
def klant_wijzigen(klant_id):
    """Wijzigt een bestaande klant."""
    klant = admin_model.get_klant(klant_id)

    if not klant:
        flash("Klant niet gevonden.", "fout")
        return redirect(url_for("admin.klanten"))

    if request.method == "POST":
        voornaam      = request.form.get("voornaam", "").strip()
        achternaam    = request.form.get("achternaam", "").strip()
        username      = request.form.get("username", "").strip()
        email         = request.form.get("email", "").strip()
        nieuw_password = request.form.get("password", "").strip()
        telefoon      = request.form.get("telefoon", "").strip()

        # Validatie
        if not all([voornaam, achternaam, username, email]):
            flash("Vul alle verplichte velden in.", "fout")
            return redirect(url_for("admin.klant_wijzigen", klant_id=klant_id))

        if len(username) < 3:
            flash("Gebruikersnaam moet minstens 3 tekens bevatten.", "fout")
            return redirect(url_for("admin.klant_wijzigen", klant_id=klant_id))

        if "@" not in email or "." not in email:
            flash("Voer een geldig e-mailadres in.", "fout")
            return redirect(url_for("admin.klant_wijzigen", klant_id=klant_id))

        if nieuw_password and len(nieuw_password) < 8:
            flash("Nieuw wachtwoord moet minstens 8 tekens bevatten.", "fout")
            return redirect(url_for("admin.klant_wijzigen", klant_id=klant_id))

        # Controleer of username al bestaat bij andere gebruiker
        if admin_model.username_exists_behalve(username, klant["user_id"]):
            flash("Deze gebruikersnaam is al in gebruik door een andere gebruiker.", "fout")
            return redirect(url_for("admin.klant_wijzigen", klant_id=klant_id))

        # Controleer of email al bestaat bij andere gebruiker
        if admin_model.email_exists_behalve(email, klant["user_id"]):
            flash("Dit e-mailadres is al in gebruik door een andere gebruiker.", "fout")
            return redirect(url_for("admin.klant_wijzigen", klant_id=klant_id))

        # Klant wijzigen
        succes = admin_model.wijzig_klant(
            klant_id, voornaam, achternaam, username, email, telefoon, nieuw_password
        )

        if succes:
            flash(f"Klant '{voornaam} {achternaam}' succesvol bijgewerkt. ✅", "succes")
            return redirect(url_for("admin.klanten"))
        else:
            flash("Er is een fout opgetreden.", "fout")

    return render_template("admin/klant_wijzigen.html", klant=klant)


@admin_bp.route("/klanten/verwijderen/<int:klant_id>", methods=["POST"])
@login_vereist
def klant_verwijderen(klant_id):
    """Verwijdert een klant."""
    succes = admin_model.verwijder_klant(klant_id)
    if succes:
        flash("Klant succesvol verwijderd.", "succes")
    else:
        flash("Verwijderen mislukt.", "fout")
    return redirect(url_for("admin.klanten"))


# ── Afsprakenbeheer ───────────────────────────────────────────────────────

@admin_bp.route("/afspraken")
@login_vereist
def afspraken():
    """Overzicht van alle afspraken met filters."""
    zoekterm = request.args.get("zoekterm", "").strip()
    status_filter = request.args.get("status", "").strip()
    kapper_filter = request.args.get("kapper", "").strip()

    # Haal kappers op voor filter dropdown
    kappers = admin_model.get_alle_kappers()

    afspraken = admin_model.get_alle_afspraken(zoekterm, status_filter, kapper_filter)
    return render_template(
        "admin/afspraken.html",
        afspraken=afspraken, zoekterm=zoekterm,
        status_filter=status_filter, kapper_filter=kapper_filter, kappers=kappers
    )


@admin_bp.route("/afspraken/annuleren/<int:afspraak_id>", methods=["POST"])
@login_vereist
def afspraak_annuleren(afspraak_id):
    """Annuleert een afspraak."""
    succes = admin_model.annuleer_afspraak(afspraak_id)
    if succes:
        flash("Afspraak succesvol geannuleerd.", "succes")
    else:
        flash("Annuleren mislukt. Alleen geplande afspraken kunnen worden geannuleerd.", "fout")
    return redirect(url_for("admin.afspraken"))


@admin_bp.route("/afspraken/verwijderen/<int:afspraak_id>", methods=["POST"])
@login_vereist
def afspraak_verwijderen(afspraak_id):
    """Verwijdert een afspraak."""
    succes = admin_model.verwijder_afspraak(afspraak_id)
    if succes:
        flash("Afspraak succesvol verwijderd.", "succes")
    else:
        flash("Verwijderen mislukt.", "fout")
    return redirect(url_for("admin.afspraken"))


# ── Rapportage ───────────────────────────────────────────────────────────

@admin_bp.route("/rapporten")
@login_vereist
def rapporten():
    """Toont uitgebreide rapportage met statistieken."""
    kapper_filter = request.args.get("kapper", "").strip()

    # Haal kappers op voor filter dropdown
    kappers = admin_model.get_alle_kappers()

    rapportage = admin_model.get_uitgebreide_rapportage(kapper_filter)
    return render_template(
        "admin/rapporten.html",
        rapportage=rapportage,
        kapper_filter=kapper_filter,
        kappers=kappers
    )
