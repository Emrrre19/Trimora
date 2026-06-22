"""
kapper_controller.py - Trimora kapper routes
Flask blueprint voor het volledige kapperdashboard.
"""

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)
from models.kapper_model import KapperModel
from functools import wraps

kapper_bp = Blueprint("kapper", __name__)
kapper_model = KapperModel()


def login_vereist(f):
    """Decorator: controleert of de gebruiker is ingelogd als kapper."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "kapper":
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return decorated


def get_kapper_id() -> int:
    """Hulpfunctie: haalt kapper_id op uit sessie of database."""
    info = kapper_model.get_kapper_info(session["user_id"])
    return info.get("kapper_id")


# ── Dashboard ──────────────────────────────────────────────────────────

@kapper_bp.route("/dashboard")
@login_vereist
def dashboard():
    kapper    = kapper_model.get_kapper_info(session["user_id"])
    stats     = kapper_model.get_statistieken(kapper["kapper_id"])
    vandaag   = kapper_model.get_afspraken_vandaag(kapper["kapper_id"])
    return render_template(
        "kapper/dashboard.html",
        kapper=kapper, stats=stats, vandaag=vandaag
    )


# ── Agenda ─────────────────────────────────────────────────────────────

@kapper_bp.route("/agenda")
@login_vereist
def agenda():
    kapper    = kapper_model.get_kapper_info(session["user_id"])
    afspraken = kapper_model.get_afspraken(kapper["kapper_id"])
    return render_template(
        "kapper/agenda.html",
        kapper=kapper, afspraken=afspraken
    )


@kapper_bp.route("/afspraak/<int:afspraak_id>/status/<status>", methods=["POST"])
@login_vereist
def wijzig_status(afspraak_id, status):
    """Wijzigt de status van een afspraak (Voltooid/Geannuleerd)."""
    toegestaan = ["Voltooid", "Geannuleerd"]
    if status in toegestaan:
        kapper_model.zet_afspraak_status(afspraak_id, status)
        flash(f"Afspraak gemarkeerd als {status}.", "succes")
    return redirect(url_for("kapper.agenda"))


# ── Diensten ───────────────────────────────────────────────────────────

@kapper_bp.route("/diensten")
@login_vereist
def diensten():
    kapper   = kapper_model.get_kapper_info(session["user_id"])
    diensten = kapper_model.get_diensten(kapper["kapper_id"])
    return render_template(
        "kapper/diensten.html",
        kapper=kapper, diensten=diensten
    )


@kapper_bp.route("/diensten/toevoegen", methods=["POST"])
@login_vereist
def dienst_toevoegen():
    kapper = kapper_model.get_kapper_info(session["user_id"])
    naam        = request.form.get("naam", "").strip()
    beschrijving= request.form.get("beschrijving", "").strip()
    duur        = request.form.get("duur_minuten", "30")
    prijs       = request.form.get("prijs", "0")

    if not naam:
        flash("Vul een naam in voor de dienst.", "fout")
        return redirect(url_for("kapper.diensten"))

    try:
        duur  = int(duur)
        prijs = float(prijs)
    except ValueError:
        flash("Ongeldige duur of prijs.", "fout")
        return redirect(url_for("kapper.diensten"))

    succes = kapper_model.voeg_dienst_toe(
        kapper["kapper_id"], naam, beschrijving, duur, prijs
    )
    if succes:
        flash(f"Dienst '{naam}' succesvol toegevoegd. ✅", "succes")
    else:
        flash("Er is een fout opgetreden.", "fout")
    return redirect(url_for("kapper.diensten"))


@kapper_bp.route("/diensten/wijzigen/<int:dienst_id>", methods=["GET", "POST"])
@login_vereist
def dienst_wijzigen(dienst_id):
    kapper = kapper_model.get_kapper_info(session["user_id"])
    dienst = kapper_model.get_dienst(dienst_id)

    if not dienst or dienst.get("kapper_id") != kapper["kapper_id"]:
        flash("Dienst niet gevonden.", "fout")
        return redirect(url_for("kapper.diensten"))

    if request.method == "POST":
        naam         = request.form.get("naam", "").strip()
        beschrijving = request.form.get("beschrijving", "").strip()
        duur         = request.form.get("duur_minuten", "30")
        prijs        = request.form.get("prijs", "0")

        try:
            duur  = int(duur)
            prijs = float(prijs)
        except ValueError:
            flash("Ongeldige duur of prijs.", "fout")
            return redirect(url_for("kapper.dienst_wijzigen", dienst_id=dienst_id))

        succes = kapper_model.wijzig_dienst(dienst_id, naam, beschrijving, duur, prijs)
        if succes:
            flash(f"Dienst '{naam}' succesvol bijgewerkt. ✅", "succes")
            return redirect(url_for("kapper.diensten"))
        else:
            flash("Er is een fout opgetreden.", "fout")

    return render_template("kapper/dienst_wijzigen.html", dienst=dienst)


@kapper_bp.route("/diensten/verwijderen/<int:dienst_id>", methods=["POST"])
@login_vereist
def dienst_verwijderen(dienst_id):
    kapper = kapper_model.get_kapper_info(session["user_id"])
    dienst = kapper_model.get_dienst(dienst_id)

    if not dienst or dienst.get("kapper_id") != kapper["kapper_id"]:
        flash("Dienst niet gevonden.", "fout")
        return redirect(url_for("kapper.diensten"))

    succes = kapper_model.verwijder_dienst(dienst_id)
    if succes:
        flash("Dienst succesvol verwijderd.", "succes")
    else:
        flash("Verwijderen mislukt.", "fout")
    return redirect(url_for("kapper.diensten"))


# ── Beschikbaarheid ────────────────────────────────────────────────────

@kapper_bp.route("/beschikbaarheid")
@login_vereist
def beschikbaarheid():
    kapper          = kapper_model.get_kapper_info(session["user_id"])
    beschikbaarheid = kapper_model.get_beschikbaarheid(kapper["kapper_id"])
    return render_template(
        "kapper/beschikbaarheid.html",
        kapper=kapper, beschikbaarheid=beschikbaarheid
    )


@kapper_bp.route("/beschikbaarheid/toevoegen", methods=["POST"])
@login_vereist
def beschikbaarheid_toevoegen():
    kapper    = kapper_model.get_kapper_info(session["user_id"])
    datum     = request.form.get("datum", "")
    starttijd = request.form.get("starttijd", "")
    eindtijd  = request.form.get("eindtijd", "")

    if not all([datum, starttijd, eindtijd]):
        flash("Vul alle velden in.", "fout")
        return redirect(url_for("kapper.beschikbaarheid"))

    succes, fout = kapper_model.voeg_beschikbaarheid_toe(
        kapper["kapper_id"], datum, starttijd, eindtijd
    )
    if succes:
        flash(f"Beschikbaarheid toegevoegd voor {datum}. ✅", "succes")
    else:
        flash(fout, "fout")
    return redirect(url_for("kapper.beschikbaarheid"))


@kapper_bp.route("/beschikbaarheid/verwijderen/<int:beschikbaarheid_id>", methods=["POST"])
@login_vereist
def beschikbaarheid_verwijderen(beschikbaarheid_id):
    succes = kapper_model.verwijder_beschikbaarheid(beschikbaarheid_id)
    if succes:
        flash("Beschikbaarheid verwijderd.", "succes")
    else:
        flash("Verwijderen mislukt.", "fout")
    return redirect(url_for("kapper.beschikbaarheid"))



@kapper_bp.route("/beschikbaarheid/herhaling", methods=["POST"])
@login_vereist
def beschikbaarheid_herhaling():
    """Voegt herhalende beschikbaarheid toe voor meerdere weekdagen."""
    kapper     = kapper_model.get_kapper_info(session["user_id"])
    van_datum  = request.form.get("van_datum", "")
    tot_datum  = request.form.get("tot_datum", "")
    starttijd  = request.form.get("starttijd", "")
    eindtijd   = request.form.get("eindtijd", "")

    # Geselecteerde weekdagen ophalen (0=ma, 1=di, ..., 6=zo)
    dag_map = {
        "maandag": 0, "dinsdag": 1, "woensdag": 2,
        "donderdag": 3, "vrijdag": 4, "zaterdag": 5, "zondag": 6
    }
    dagen = []
    for dag_naam, dag_nr in dag_map.items():
        if request.form.get(dag_naam):
            dagen.append(dag_nr)

    if not all([van_datum, tot_datum, starttijd, eindtijd]):
        flash("Vul alle velden in.", "fout")
        return redirect(url_for("kapper.beschikbaarheid"))

    if not dagen:
        flash("Selecteer minstens 1 dag van de week.", "fout")
        return redirect(url_for("kapper.beschikbaarheid"))

    toegevoegd, overgeslagen, fout = kapper_model.voeg_herhalende_beschikbaarheid_toe(
        kapper["kapper_id"], dagen, van_datum, tot_datum, starttijd, eindtijd
    )

    if fout:
        flash(fout, "fout")
    else:
        bericht = f"{toegevoegd} dag(en) succesvol toegevoegd. ✅"
        if overgeslagen > 0:
            bericht += f" ({overgeslagen} dag(en) overgeslagen wegens overlap)"
        flash(bericht, "succes")

    return redirect(url_for("kapper.beschikbaarheid"))



# ── Profiel ────────────────────────────────────────────────────────────

@kapper_bp.route("/profiel", methods=["GET", "POST"])
@login_vereist
def profiel():
    kapper = kapper_model.get_kapper_info(session["user_id"])
    statistieken = kapper_model.get_profiel_statistieken(kapper["kapper_id"])

    if request.method == "POST":
        salon_naam   = request.form.get("salon_naam", "").strip()
        telefoon     = request.form.get("telefoon", "").strip()
        adres        = request.form.get("adres", "").strip()
        omschrijving = request.form.get("omschrijving", "").strip()

        if not salon_naam:
            flash("Salonnaam is verplicht.", "fout")
            return redirect(url_for("kapper.profiel"))

        succes = kapper_model.update_profiel(
            kapper["kapper_id"], salon_naam, telefoon, adres, omschrijving
        )
        if succes:
            flash("Profiel succesvol bijgewerkt. ✅", "succes")
        else:
            flash("Er is een fout opgetreden.", "fout")
        return redirect(url_for("kapper.profiel"))

    return render_template("kapper/profiel.html", kapper=kapper, statistieken=statistieken)
