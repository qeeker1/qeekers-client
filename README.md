# Qeekers Client

**Download:** https://qeeker1.github.io/qeekers-client/

Eigener Minecraft-Client für ThunderSMP – mit Microsoft-Login, Ein-Klick-Server-Join und Custom Capes.

```
qeekers-client/
├── launcher/      Electron-Launcher (die App, die Spieler installieren)
├── mod/           Fabric-Mod (Grundlage 1.20.x/1.21.1); mod-1.21.11 = Grundlage ab 1.21.9; mod-26 = Grundlage ab 26.1 (offizielle Namen); tools/mods.py baut daraus alle Versionen
├── cape-server/   Kleiner Server, der Capes speichert und ausliefert
├── branding/      Logo als Vektor (SVG) + PNG in allen Größen, weiß und farbig (color/)
├── tools/         make_cosmetics.py (Cosmetics) und make_capes.py (Capes inkl. Elytra & Animationen)
└── .github/       Automatischer Build von Mod + Windows-Installer
```

## Funktionen

- **Play** – Profil und Server wählen, ein Klick startet und joint direkt
- **Profile** – beliebig viele Profile mit eigener Minecraft-Version (Fabric oder Vanilla), eigenen Mods und Welten
- **Mods** – an/aus schalten, entfernen, Dateien hinzufügen, Suche + Installation über Modrinth (inkl. benötigter Mods)
- **Skins** – Skin-Bibliothek mit 3D-Vorschau, hochladen (Classic/Slim), mit einem Klick bei Minecraft setzen
- **Outfits** – Skin + Cape + Cosmetics zusammen speichern und wieder anziehen
- **Capes** – 36 Capes: 8 animierte, 7 nur mit Logo, qeeker, PurpleBlud, ThunderSMP, Saison, Muster. Tabs Alle / Eigene /
  Favoriten / Minecraft, 3D-Vorschau als Cape oder Elytra (echte Flügelform), blattdünn, offizielle Minecraft-Capes
- **Cosmetics** – 40 Teile in Sets (qeeker, Winterzauber, Froststurm, Phönix, Donner, Void, Klassiker): runde Formen,
  Farbverläufe, Flügel mit Gelenk und Flügelschlag, schwingende Mützen/Ohren/Schwänze, pulsierendes Leuchten,
  Begleiter und Partikel-Auren – im Shop-Look mit 3D-Vorschau
- **Shop** – Q-Coins (tägliche Belohnung), Featured-Sets mit 3D-Vorschau, täglich wechselnde Angebote mit Rabatt,
  Set-Bundles (-25 %), exklusive Team-Capes, Kauf mit Besitzprüfung auf dem Server
- **Server** – Live-Status mit echtem Server-Logo, MOTD, Spielerzahl und Ping
- **Einstellungen** – Akzentfarbe, Animationen, RAM, Fenstergröße, Vollbild, JVM-Argumente, Java-Pfad, Verhalten nach dem Start

## So funktioniert's

1. Der Spieler loggt sich im Launcher mit seinem Microsoft-Account ein (echter Minecraft-Account nötig).
2. Im Tab **Capes** wählt er ein Cape aus oder lädt ein eigenes hoch. Der Launcher schickt es an den **Cape-Server**,
   der über Mojang prüft, dass der Login echt ist. Niemand kann also ein Cape für einen fremden Account setzen.
3. Beim Klick auf **Play** installiert der Launcher Fabric und die Qeekers-Mod und verbindet direkt mit dem gewählten Server.
4. Die Mod fragt für jeden Spieler in Sichtweite beim Cape-Server nach und zeigt dessen Cape (auch auf der Elytra).

> Capes sehen nur Spieler, die den Qeekers Client benutzen. Für alle anderen sieht man das normale Minecraft-Cape (oder keins).

---

## 1. Cape-Server starten

Du brauchst Node.js 18 oder neuer. Es gibt keine Abhängigkeiten, die du installieren musst.

```bash
cd cape-server
node server.js              # läuft auf Port 8080
```

Einstellungen über Umgebungsvariablen:

| Variable        | Standard   | Bedeutung                                                     |
|-----------------|------------|---------------------------------------------------------------|
| `PORT`          | `8080`     | Port                                                          |
| `CAPE_DIR`      | `./capes`  | Ordner für die Cape-Bilder                                    |
| `ALLOWED_UUIDS` | leer       | Nur diese UUIDs dürfen Capes setzen (kommagetrennt), z. B. für Ränge |

Für echte Spieler muss der Server im Internet erreichbar sein, z. B. auf einem kleinen VPS. Am besten mit HTTPS unter
einer Subdomain wie `capes.thundersmp.net`. Mit Caddy reicht diese Caddyfile-Zeile:

```
capes.thundersmp.net {
    reverse_proxy localhost:8080
}
```

Der Server speichert auch die angelegten Cosmetics (`GET /cosmetics/<uuid>.json`, `PUT /cosmetics`).

Die Adresse trägst du danach im Launcher unter **Einstellungen → Cape-Server** ein. Ändere dann am besten auch den
Standardwert `capeApi` in `launcher/main.js`, damit alle Spieler ihn automatisch haben.

## 2. Mod bauen

**Einfachster Weg:** Lade das Projekt auf GitHub hoch. Der Workflow unter `.github/workflows/build.yml` baut die Mod
und einen fertigen Windows-Installer. Beides findest du unter *Actions → letzter Lauf → Artifacts*.

**Lokal:** Java 17+ und Gradle 8.8 installieren und dann:

```bash
cd mod
gradle build
```

Oder öffne den Ordner `mod` in IntelliJ IDEA, das richtet Gradle selbst ein.
Die fertige Datei `mod/build/libs/qeekers-client-1.0.0.jar` kommt nach `launcher/resources/mods/`.

## 3. Launcher starten / bauen

```bash
cd launcher
npm install
npm start          # zum Testen
npm run dist       # erstellt den Installer in launcher/dist/
```

Spieler brauchen **Java 17 oder neuer** (z. B. [Adoptium Temurin](https://adoptium.net)). Der Pfad lässt sich in den
Einstellungen festlegen. Spieldaten landen in `%APPDATA%\.qeekers`, das Log unter `%APPDATA%\.qeekers\launcher.log`.

---

## Design & Farben

Der Launcher ist clean in Weiß gehalten. Unter **Einstellungen → Akzentfarbe** kann jeder Spieler eine Farbe wählen
(10 Vorgaben + eigene Farbe). Sie färbt Logo-Blitz, Play-Button, Navigation, Fortschrittsbalken usw.
Die Standardfarbe steht als `accent` in `DEFAULT_CONFIG` in `launcher/main.js`. Die Vorgaben stehen in `ACCENTS` in
`launcher/renderer/app.js`.

## Eigene Capes erstellen

- Die mitgelieferten Capes sind HD (1024×512), damit Logo und Schrift glatt aussehen.
- Format: PNG, **64×32** (Vanilla-Layout) oder HD-Vielfache (128×64 … 1024×512). OptiFine-Capes (46×22) gehen auch.
- Max. 1 MB.
- Die sichtbare Rückseite ist der Bereich x 1–10, y 1–16 (bei 64×32).
- Neue Capes für alle: PNG nach `launcher/resources/capes/` legen und den Namen in `CAPE_NAMES` in `launcher/main.js` eintragen.

## Version & Server

Die Mod gibt es für jede Version von 1.20.2 bis 26.4.1. Läuft ThunderSMP auf einer neueren Version, braucht der Server
**ViaVersion** (+ ViaBackwards), damit 1.20.4-Spieler joinen können. Die Server-Liste lässt sich im Launcher bearbeiten.
Die Voreinstellung steht in `DEFAULT_CONFIG` in `launcher/main.js`.

## Shop & Q-Coins

Preise, Bundles und Tagesangebote stehen in `launcher/resources/shop.json` (erzeugt von `python3 tools/make_shop.py`).
Der Cape-Server liest dieselbe Datei (`SHOP_FILE`) und prüft bei jedem Kauf und beim Anlegen von Capes/Cosmetics,
ob der Spieler das Item besitzt. Shop-Capes kopiert der Server selbst aus `CAPE_PRESETS_DIR`
(Standard: `../launcher/resources/capes`).

- Neue Spieler starten mit 200 Q-Coins, alle 20 Stunden gibt es 50 als tägliche Belohnung.
- Coins oder Items gutschreiben (z. B. nach einem Tebex-Kauf oder für Team-Capes wie PurpleBlud):

```bash
curl -X POST https://capes.thundersmp.net/admin/grant \
  -H "X-Admin-Key: DEIN_GEHEIMER_KEY" \
  -d '{"uuid":"<uuid>","coins":1000,"items":["cape:purpleblud"]}'
```

Dafür beim Start `ADMIN_KEY=DEIN_GEHEIMER_KEY` setzen. Den Link zum Coins-Kaufen (z. B. dein Tebex-Store) trägst du
im Launcher unter Einstellungen → Shop ein.

## Animierte Capes

Animierte Capes sind ein PNG mit mehreren Einzelbildern untereinander (jedes Bild im 64×32-Layout bzw. HD-Vielfachen),
100 ms pro Bild. Launcher, Mod und Cape-Server erkennen das automatisch (max. 64 Bilder, 3 MB).
Alle mitgelieferten Capes erzeugt `python3 tools/make_capes.py` (braucht Playwright + Pillow).

## Eigene Cosmetics

Alle Cosmetics stehen in `tools/make_cosmetics.py` (Würfel mit Farbe, Leuchten, Transparenz, Drehung, Flügelschlag,
Drehen, Schweben, Partikel). Nach einer Änderung `python3 tools/make_cosmetics.py` ausführen – der Launcher und die Mod
(beim nächsten Build) benutzen dann automatisch die neue Datei `launcher/resources/cosmetics.json`.

## Nächste Ideen

- Cape- und Cosmetic-Shop über Tebex (z. B. Legendär-Teile nur für Käufer)
- Animierte Capes, Cosmetics (Hüte, Flügel)
- Auto-Update für Launcher und Mod
- Java automatisch mitliefern
- Weitere Minecraft-Versionen

## Deinstallieren

Windows-Einstellungen → Apps → „Qeekers Client“ → Deinstallieren.

## Code signing policy

The Windows installer is **not signed yet**. We are applying for free code signing by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org).

- Releases are built only by GitHub Actions from this repository ([build.yml](.github/workflows/build.yml)).
- Committers and reviewers: [qeeker1](https://github.com/qeeker1)
- Approvers: [qeeker1](https://github.com/qeeker1)
- Privacy policy: https://qeeker1.github.io/qeekers-client/datenschutz.html

## Lizenz

[MIT](LICENSE). Fremde Bausteine behalten ihre eigene Lizenz, zum Beispiel [skinview3d](launcher/renderer/vendor/skinview3d-LICENSE.txt).
Kein offizielles Minecraft-Produkt, keine Verbindung zu Mojang oder Microsoft.
