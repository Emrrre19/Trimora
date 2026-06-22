"""
app.py - Trimora Flask opstartpunt
Initialiseert de Flask-applicatie en registreert alle blueprints.
"""

from flask import Flask, redirect, url_for
from controllers.auth_controller import auth_bp
from controllers.klant_controller import klant_bp
from controllers.kapper_controller import kapper_bp
from controllers.admin_controller import admin_bp
from controllers.zoek_controller import zoek_bp

app = Flask(__name__)

# Geheime sleutel voor sessies — verander dit in productie!
app.secret_key = "trimora_geheime_sleutel_2025"

# Blueprints registreren
app.register_blueprint(auth_bp)
app.register_blueprint(klant_bp,  url_prefix="/klant")
app.register_blueprint(kapper_bp, url_prefix="/kapper")
app.register_blueprint(admin_bp,  url_prefix="/admin")
app.register_blueprint(zoek_bp,   url_prefix="/klant")


@app.route("/")
def index():
    """Hoofdpagina verwijst door naar login."""
    return redirect(url_for("auth.login"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
