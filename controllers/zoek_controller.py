"""
zoek_controller.py - Trimora zoekroutes
Flask blueprint voor het zoeken van kappers en boeken van afspraken.
"""

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from models.zoek_model import ZoekModel
from datetime import datetime, timedelta
from functools import wraps

zoek_bp = Blueprint("zoek", __name__)
zoek_model = ZoekModel()


def login_vereist(f):
    """Decorator: controleert of de gebruiker is ingelogd als klant."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "klant":
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


# ── Zoek kappers ───────────────────────────────────────────────────────

@zoek_bp.route("/zoek", methods=["GET", "POST"])
@login_vereist
def zoek():
    """Zoekpagina voor kappers."""
    zoekterm = ""
    kappers  = zoek_model.zoek_kappers()   # Standaard: alle kappers

    if request.method == "POST":
        zoekterm = request.form.get("zoekterm", "").strip()
        kappers  = zoek_model.zoek_kappers(zoekterm)

    return render_template(
        "klant/zoek_kapper.html",
        kappers=kappers,
        zoekterm=zoekterm
    )


# ── Kapperprofiel ──────────────────────────────────────────────────────

@zoek_bp.route("/kapper/<int:kapper_id>")
@login_vereist
def kapper_profiel(kapper_id: int):
    """Toont het profiel van een kapper met diensten."""
    profiel  = zoek_model.get_kapper_profiel(kapper_id)
    diensten = zoek_model.get_diensten(kapper_id)

    if not profiel:
        flash("Kapper niet gevonden.", "fout")
        return redirect(url_for("zoek.zoek"))

    return render_template(
        "klant/kapper_profiel.html",
        profiel=profiel,
        diensten=diensten
    )


# ── Agenda bekijken ────────────────────────────────────────────────────

@zoek_bp.route("/kapper/<int:kapper_id>/agenda")
@login_vereist
def kapper_agenda(kapper_id: int):
    """Toont de beschikbaarheid van een kapper."""
    profiel        = zoek_model.get_kapper_profiel(kapper_id)
    diensten       = zoek_model.get_diensten(kapper_id)
    beschikbaarheid = zoek_model.get_beschikbaarheid(kapper_id)

    if not profiel:
        flash("Kapper niet gevonden.", "fout")
        return redirect(url_for("zoek.zoek"))

    # MySQL geeft TIME-kolommen terug als timedelta-objecten.
    # Converteer deze naar strings (en datum naar isoformat) zodat
    # ze door Jinja's |tojson filter naar JavaScript kunnen worden gestuurd.
    beschikbaarheid_json = []
    for b in beschikbaarheid:
        beschikbaarheid_json.append({
            "beschikbaarheid_id": b["beschikbaarheid_id"],
            "datum":     str(b["datum"]),
            "starttijd": _tijd_naar_string(b["starttijd"]),
            "eindtijd":  _tijd_naar_string(b["eindtijd"]),
        })

    diensten_json = []
    for d in diensten:
        diensten_json.append({
            "dienst_id":    d["dienst_id"],
            "naam":         d["naam"],
            "beschrijving": d.get("beschrijving") or "",
            "duur_minuten": d["duur_minuten"],
            "prijs":        float(d["prijs"]),
        })

    return render_template(
        "klant/kapper_agenda.html",
        profiel=profiel,
        diensten=diensten,
        beschikbaarheid=beschikbaarheid,
        beschikbaarheid_json=beschikbaarheid_json,
        diensten_json=diensten_json
    )


def _tijd_naar_string(waarde) -> str:
    """
    Converteert een MySQL TIME-waarde (timedelta of string) naar 'HH:MM'.
    """
    if isinstance(waarde, str):
        return waarde[:5]
    # timedelta-object: bereken uren en minuten
    totale_seconden = int(waarde.total_seconds())
    uren    = totale_seconden // 3600
    minuten = (totale_seconden % 3600) // 60
    return f"{uren:02d}:{minuten:02d}"


# ── Afspraak boeken ────────────────────────────────────────────────────

@zoek_bp.route("/kapper/<int:kapper_id>/boek", methods=["POST"])
@login_vereist
def boek_afspraak(kapper_id: int):
    """Verwerkt het boeken van een afspraak."""
    dienst_id  = request.form.get("dienst_id")
    datum      = request.form.get("datum")
    starttijd  = request.form.get("starttijd")

    # Validatie
    if not all([dienst_id, datum, starttijd]):
        flash("Vul alle velden in om een afspraak te boeken.", "fout")
        return redirect(url_for("zoek.kapper_agenda", kapper_id=kapper_id))

    # Eindtijd berekenen op basis van dienstduur
    diensten = zoek_model.get_diensten(kapper_id)
    dienst   = next((d for d in diensten if str(d["dienst_id"]) == str(dienst_id)), None)

    if not dienst:
        flash("Dienst niet gevonden.", "fout")
        return redirect(url_for("zoek.kapper_agenda", kapper_id=kapper_id))

    # Eindtijd berekenen
    start_dt = datetime.strptime(f"{datum} {starttijd}", "%Y-%m-%d %H:%M")
    eind_dt  = start_dt + timedelta(minutes=int(dienst["duur_minuten"]))
    eindtijd = eind_dt.strftime("%H:%M")

    # Klant_id ophalen
    klant_id = zoek_model.get_klant_id(session["user_id"])
    if not klant_id:
        flash("Klantprofiel niet gevonden.", "fout")
        return redirect(url_for("zoek.kapper_agenda", kapper_id=kapper_id))

    # Boeken
    succes, fout = zoek_model.boek_afspraak(
        klant_id, kapper_id, int(dienst_id),
        datum, starttijd, eindtijd
    )

    if succes:
        flash(
            f"Afspraak succesvol geboekt op {datum} om {starttijd} "
            f"voor {dienst['naam']}! ✅",
            "succes"
        )
        return redirect(url_for("klant.afspraken"))
    else:
        flash(f"Boeken mislukt: {fout}", "fout")
        return redirect(url_for("zoek.kapper_agenda", kapper_id=kapper_id))
