"""
klant_controller.py - Trimora klant routes
Flask blueprint voor het klantdashboard.
"""

from flask import Blueprint, render_template, request, redirect, url_for, session
from models.klant_model import KlantModel
from functools import wraps

klant_bp = Blueprint("klant", __name__)
klant_model = KlantModel()


def login_vereist(f):
    """Decorator: controleert of de gebruiker is ingelogd als klant."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "klant":
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


@klant_bp.route("/dashboard")
@login_vereist
def dashboard():
    """Klant homepagina met statistieken en volgende afspraak."""
    user_id   = session["user_id"]
    stats     = klant_model.get_statistieken(user_id)
    volgende  = klant_model.get_volgende_afspraak(user_id)
    return render_template(
        "klant/dashboard.html",
        stats=stats,
        volgende=volgende
    )


@klant_bp.route("/afspraken")
@login_vereist
def afspraken():
    """Overzicht van alle afspraken van de klant."""
    user_id   = session["user_id"]
    afspraken = klant_model.get_afspraken(user_id)
    return render_template("klant/afspraken.html", afspraken=afspraken)


@klant_bp.route("/afspraken/annuleer/<int:afspraak_id>", methods=["POST"])
@login_vereist
def annuleer(afspraak_id):
    """Annuleert een afspraak."""
    klant_model.annuleer_afspraak(afspraak_id)
    return redirect(url_for("klant.afspraken"))


@klant_bp.route("/profiel", methods=["GET", "POST"])
@login_vereist
def profiel():
    """Profielpagina van de klant."""
    user_id = session["user_id"]
    info = klant_model.get_klant_info(user_id)

    if request.method == "POST":
        voornaam = request.form.get("voornaam", "").strip()
        achternaam = request.form.get("achternaam", "").strip()
        email = request.form.get("email", "").strip()
        telefoon = request.form.get("telefoon", "").strip()

        if not telefoon:
            flash("Telefoonnummer is verplicht.", "fout")
            return redirect(url_for("klant.profiel"))

        succes = klant_model.update_profiel(
            info["klant_id"], telefoon, voornaam, achternaam, email
        )
        if succes:
            flash("Profiel succesvol bijgewerkt. ✅", "succes")
            # Update session data
            if voornaam:
                session["voornaam"] = voornaam
            if achternaam:
                session["achternaam"] = achternaam
            if email:
                session["email"] = email
        else:
            flash("Er is een fout opgetreden.", "fout")

        return redirect(url_for("klant.profiel"))

    return render_template("klant/profiel.html", info=info)
