/**
 * trimora.js - Trimora JavaScript hulpfuncties
 */

document.addEventListener("DOMContentLoaded", function () {

    // ── Registratie: kapper/klant toggle ──────────────────────────────
    const rolKnoppen = document.querySelectorAll('input[name="rol"]');
    const kapperVelden = document.getElementById("kapperVelden");

    if (rolKnoppen.length && kapperVelden) {
        rolKnoppen.forEach(function (knop) {
            knop.addEventListener("change", function () {
                if (this.value === "kapper") {
                    kapperVelden.classList.add("zichtbaar");
                } else {
                    kapperVelden.classList.remove("zichtbaar");
                }
            });
        });
    }

    // ── Automatisch foutberichten verbergen na 5 seconden ─────────────
    const alerts = document.querySelectorAll(".alert");
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.transition = "opacity 0.5s";
            alert.style.opacity = "0";
            setTimeout(function () { alert.remove(); }, 500);
        }, 5000);
    });

});
