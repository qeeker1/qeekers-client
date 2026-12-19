# Qeekers Client

Eigener Minecraft-Client für ThunderSMP – mit Microsoft-Login, Ein-Klick-Server-Join und Custom Capes.

```
qeekers-client/
├── launcher/      Electron-Launcher (die App, die Spieler installieren)
├── mod/           Fabric-Mod für 1.20.4 – zeigt die Capes im Spiel an
├── cape-server/   Kleiner Server, der Capes speichert und ausliefert
├── branding/      Logo als Vektor (SVG) + PNG in allen Größen, weiß und farbig (color/)
└── .github/       Automatischer Build von Mod + Windows-Installer
```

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

Der Client läuft auf **Minecraft 1.20.4**. Läuft ThunderSMP auf einer neueren Version, braucht der Server
**ViaVersion** (+ ViaBackwards), damit 1.20.4-Spieler joinen können. Die Server-Liste lässt sich im Launcher bearbeiten.
Die Voreinstellung steht in `DEFAULT_CONFIG` in `launcher/main.js`.

## Nächste Ideen

- Cape-Shop über Tebex (Cape-Server mit `ALLOWED_UUIDS` oder eigener Rang-Abfrage)
- Animierte Capes, Cosmetics (Hüte, Flügel)
- Auto-Update für Launcher und Mod
- Java automatisch mitliefern
- Weitere Minecraft-Versionen
