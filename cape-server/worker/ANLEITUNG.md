# Cape-Server kostenlos auf Cloudflare (ohne Karte)

1. Konto anlegen: https://dash.cloudflare.com/sign-up (nur E-Mail + Passwort).
2. **Shop-Capes hochladen:** Workers & Pages -> Erstellen -> Pages -> „Assets hochladen“,
   Projektname `qeekers-capes`, Ordner `capes-site` hochladen.
   Danach liegen die Capes unter `https://qeekers-capes.qeekers.workers.dev/<name>.png`.
3. **Speicher anlegen:** Storage & Databases -> KV -> Namespace `qeekers` erstellen.
4. **Worker anlegen:** Workers & Pages -> Erstellen -> Worker „Hello World“, Name `qeekers-capes-api`,
   dann „Code bearbeiten“ und den kompletten Inhalt von `worker.js` einfügen -> Deploy.
5. **Worker-Einstellungen** (Settings -> Bindings / Variables):
   - KV-Namespace-Binding: Name `QK` -> Namespace `qeekers`
   - Variable `PRESET_BASE` = `https://qeekers-capes.qeekers.workers.dev`
   - Secret `TEBEX_SECRET` = Webhook-Secret aus Tebex (Integrations -> Webhooks)
   - Secret `ADMIN_KEY` = ein langes, frei ausgedachtes Passwort
6. In Tebex unter Integrations -> Webhooks als Endpoint eintragen:
   `https://qeekers-capes-api.<dein-name>.workers.dev/tebex/webhook`
   und die Ereignisse payment.completed, payment.refunded, payment.dispute.opened aktivieren.
7. Im Launcher (Einstellungen) die Adresse `https://qeekers-capes-api.<dein-name>.workers.dev` als Cape-Server eintragen.

Neu bauen nach Shop-Änderungen: `python3 tools/build_worker.py`
