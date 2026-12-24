#!/bin/bash
# Startet Minecraft (Entwickler-Modus) auf einem unsichtbaren Bildschirm und fotografiert Startbildschirm, Menü und Himmel.
M=${1:-mod}; ARGS="${@:2}"
mkdir -p shots $M/run/config
if [ -n "$BOOST" ]; then mkdir -p $M/run/mods; for m in sodium lithium ferrite-core immediatelyfast entityculling iris; do
  U=$(curl -s -G -A qeekers-test "https://api.modrinth.com/v2/project/$m/version" --data-urlencode 'loaders=["fabric"]' --data-urlencode "game_versions=[\"$BOOST\"]" | jq -r '([.[]|select(.version_type=="release")]+.)[0].files[0].url // empty')
  [ -n "$U" ] && curl -s -L -o "$M/run/mods/$m.jar" "$U" && echo "$m $U" >> shots/mods.txt || echo "$m fehlt" >> shots/mods.txt; done; fi
printf 'onboardAccessibility:false\ntutorialStep:none\nskipMultiplayerWarning:true\nguiScale:2\nrenderDistance:6\nsoundCategory_master:0.2\npauseOnLostFocus:false\nlang:de_de\nfov:1.5\n' > $M/run/options.txt
echo '{"sky":"galaxie","menuSky":"sternennacht","titleScreen":true,"ownCosmetics":true,"otherCosmetics":true,"capes":true,"hudFps":true,"hudCoords":true}' > $M/run/config/qeekers-client.json
[ -n "$FILM" ] && sed -i 's/galaxie/abendrot/;s/"hudFps":true,"hudCoords":true/"hudFps":false,"hudCoords":false/' $M/run/config/qeekers-client.json && sed -i 's/renderDistance:6/renderDistance:12/' $M/run/options.txt
[[ $M == *26.4 ]] && sed -i '/guiScale/d' $M/run/options.txt; [[ $M == *26.4.1 ]] && sed -i 's/guiScale:2/guiScale:"2"/' $M/run/options.txt   # 26.4 speichert die Menügröße anders
export DISPLAY=:9 LIBGL_ALWAYS_SOFTWARE=1 SDL_VIDEO_FORCE_EGL=1 SDL_VIDEO_X11_FORCE_EGL=1
mkdir -p ~/.config/openbox; sed 's#</applications>#<application class="*"><decor>no</decor><position force="yes"><x>0</x><y>0</y></position></application></applications>#' /etc/xdg/openbox/rc.xml > ~/.config/openbox/rc.xml   # Fenster ohne Leiste
Xvfb :9 -screen 0 ${FILM:-854x480}x24 +extension GLX & sleep 2; openbox & sleep 1
# kleiner Ersatz-Server: jeder Spieler trägt, was in /tmp/outfit steht
cat > /tmp/srv.py <<'PY'
import json
from http.server import *
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        if s.path.startswith('/capes/'):
            b = open('launcher/resources/capes/anim-aurora.png', 'rb').read()
            s.send_response(200); s.send_header('Content-Type', 'image/png'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        ok = s.path.startswith('/cosmetics/'); b = json.dumps({"equipped": open('/tmp/outfit').read().split(), "adjust": {}}).encode() if ok else b''
        s.send_response(200 if ok else 404); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
ThreadingHTTPServer(('127.0.0.1', 8099), H).serve_forever()
PY
echo santa-hat gift-sack candy-cane pet-snowman dance-floor > /tmp/outfit; python3 /tmp/srv.py &
export JAVA_TOOL_OPTIONS=-Dqeekers.capeApi=http://127.0.0.1:8099
(cd $M && env -u CI -u GITHUB_ACTIONS gradle runClient --no-daemon $ARGS > "$OLDPWD/shots/log.txt" 2>&1) &
for i in $(seq 1 90); do sleep 5; grep -q "WindowInitFailed\|BUILD SUCCESSFUL" shots/log.txt && { cut -c1-300 shots/log.txt | tail -40; exit 1; }; grep -q "Sound engine started\|OpenAL initialized\|Created: .*textures/atlas/gui" shots/log.txt && break; grep -q "BUILD FAILED" shots/log.txt && exit 1; done
sleep 25; { xwininfo -root -tree; xwininfo -all -name "$(xdotool search --name Minecraft getwindowname 2>/dev/null | tail -1)"; for p in $(pgrep java); do jstack $p | grep -A25 "Render thread"; done; } > shots/fenster.txt 2>&1
shot() { import -window root "shots/$1.png"; }
W=$(xdotool search --name "Minecraft" | tail -1); xdotool windowactivate $W; xdotool windowmove $W 0 0; xdotool windowsize $W 854 480; sleep 3
# 26.4 zeigt bei dieser Fenstergröße alles halb so groß: Klickziele dafür
ziel() { [[ $M != *26.4* ]] && { echo $1 $2; return; }; case "$1 $2" in '610 50') echo 525 132;; '522 106') echo 477 160;; '718 106') echo 578 160;; '130 106') echo 275 160;; '326 106') echo 376 160;; '427 226') echo 427 240;; '427 171') echo 427 125;; '270 452') echo 349 466;; '325 384') echo 376 312;; '350 50') echo 420 132;; '690 147') echo 560 181;; '120 154') echo 262 179;; '324 154') echo 372 179;; '528 154') echo 482 179;; '120 290') echo 262 247;; '528 290') echo 482 247;; '732 290') echo 592 247;; '120 390') echo 262 315;; '324 390') echo 372 315;; '732 390') echo 592 315;; *) echo $1 $2;; esac; }
click() { xdotool mousemove $(ziel $1 $2); sleep 0.4; xdotool click 1; sleep 1.5; }
key() { xdotool keydown $1; sleep 0.25; xdotool keyup $1; sleep 1.5; }
shot 1-start; sleep 6; shot 1-start-b; click 325 384; sleep 1; shot 14-optionen; key Escape; key Shift_R; shot 2-menue-start; key Escape
xdotool getwindowgeometry $W
cp $M/run/options.txt shots/optionen.txt; click 427 226; sleep 3; shot 3-welt-erstellen          # Einzelspieler
click 427 171; [[ $M == *26.[34]* ]] || click 427 171; shot 3-welt-kreativ; click 270 452; sleep 70; shot 4-welt   # Kreativ = Befehle erlaubt
wear() { echo $1 > /tmp/outfit; key Shift_R; click 350 50; click 690 147; sleep 2; shot $2-menue; key Escape; sleep 1; }
cmd() { key t; xdotool type --delay 60 "$1"; sleep 0.5; key Return; }
if [ -n "$FILM" ]; then   # Bilder fürs Video: hochkant, gleiche Stelle mit drei Sichtfeldern
  cmd "/time set noon"; cmd "/gamerule doDaylightCycle false"; echo "frost-angel-wings gold-halo frost-dragon" > /tmp/outfit; key Shift_R; click 350 50; click 690 147; sleep 3; key Escape
  xdotool windowsize $W 1080 1920; sleep 8; key F5; shot f0; key F1; cmd "/tp @s ~ ~40 ~ 20 15"; key space; sleep 0.1; xdotool key --delay 60 space space; sleep 12; key F1; sleep 1; shot f1; key F1
  n=0; for x in 333 428 526; do n=$((n+1)); key Escape; shot p$n; xdotool mousemove 434 660; sleep 0.4; xdotool click 1; sleep 2; xdotool mousemove $x 76; sleep 0.4; xdotool click 1; sleep 1; shot o$n; key Escape; key Escape; sleep 1; for k in 1 2 3; do shot v$n-$k; sleep 0.4; done; done
  pkill java; exit 0
fi
key F5; shot 5-hinten; key F5; shot 6-vorne
wear "sky-dragon shark-hood nine-tails" 7; shot 7-vorne
key F5; key F5; shot 7-hinten
wear "snowstorm-halo balloons shield-frostschild shoe-neon-sneaker buddy-mini-qeeker soul-scythe" 8; shot 8-hinten; key F5; shot 8-vorne
wear "aura-hearts rune-circle gift-sack pixel-shades pet-cat-buddy buddy-mini-dragon" 9; shot 9-vorne; key F5; key F5; shot 9-hinten
cmd() { key t; xdotool type --delay 60 "$1"; sleep 0.5; key Return; }
cmd "/time set noon"; cmd "/item replace entity @s armor.chest with minecraft:elytra"
echo > /tmp/outfit; key Shift_R; click 350 50; click 690 147; sleep 2; key Escape; sleep 9; shot 10-elytra-pur
wear "frost-angel-wings gold-halo frost-dragon" 11; sleep 1; shot 11-elytra-fluegel
xdotool keydown Control_L keydown w; sleep 0.5; for n in 1 2 3 4 5 6 7 8; do shot 12-lauf-$n; done; xdotool keyup w keyup Control_L; sleep 1; shot 12-stand
cmd "/tp @s ~ 200 ~ 0 0"; cmd "/fill ~-4 199 ~-4 ~4 199 ~8 minecraft:stone"; cmd "/fill ~-4 200 ~5 ~4 203 ~5 minecraft:stone"; sleep 2
xdotool keydown Control_L keydown w; for n in 1 2 3 4 5 6; do shot 15-wand-$n; done; xdotool keyup w keyup Control_L; for n in 1 2 3; do shot 15-stand-$n; done
# Styles-Menü: zweimal kurz links Shift
key F5; key F5; cmd "/kill @e[type=!player]"; cmd "/item replace entity @s weapon.mainhand with minecraft:netherite_leggings"; cmd "/enchant @s minecraft:blast_protection 4"; cmd "/item replace entity @s armor.legs from entity @s weapon.mainhand"; cmd "/item replace entity @s armor.head with minecraft:diamond_helmet"
styles() { for i in 1 2; do xdotool keydown Shift_L; sleep 0.09; xdotool keyup Shift_L; sleep 0.09; done; sleep 1.2; }
styles; shot 16-styles; for t in "324 390" "120 390" "120 290" "528 290" "732 290" "528 154" "324 154"; do click $t; done; shot 16-styles-an
for n in 1 2 3 4 5 6 7 8 9; do click 732 390; case $n in 1|2|3|5|6|9) shot 16-design-$n;; esac; done; key Escape; shot 17-hud
key q; shot 17-drop; key e; sleep 1; shot 17-inventar; key Escape
xdotool keydown c; sleep 1; shot 17-zoom; xdotool keyup c
# Sortieren: Inventar und Kiste durcheinander füllen, R drücken
cmd "/gamemode survival"; cmd "/clear @s"; i=9; for b in stone:20 red_wool:7 oak_planks:12 diamond:5 stone:30 blue_wool:3 apple:9 cobblestone:40 red_wool:9 iron_pickaxe:1 lime_wool:4 stone:33; do cmd "/item replace entity @s container.$i with minecraft:${b%:*} ${b#*:}"; i=$((i+2)); done
key e; sleep 1; shot 19-inv-vorher; key r; sleep 2; shot 19-inv-nachher; key Escape
key Shift_R; click 610 50; shot 19-seite; click 522 106; shot 19-seite-farbe; key Escape; key e; sleep 1; key r; sleep 2; shot 19-inv-farbe; key Escape
key Shift_R; click 718 106; shot 19-seite-name; key Escape; key e; sleep 1; key r; sleep 2; shot 19-inv-name; key Escape; key Shift_R; click 326 106; click 350 50; key Escape
cmd "/tp @s ~ ~ ~ 0 60"; cmd "/fill ~-1 ~ ~ ~1 ~3 ~2 minecraft:air"; cmd "/setblock ~ ~ ~1 minecraft:chest"; cmd "/item replace entity @s container.35 with minecraft:dirt 5"; i=0; for b in lime_wool:4 stone:20 apple:9 red_wool:7 diamond:5 stone:60 blue_wool:3 oak_planks:12; do cmd "/item replace block ~ ~ ~1 container.$i with minecraft:${b%:*} ${b#*:}"; i=$((i+3)); done
xdotool click 3; sleep 2; shot 20-kiste-vorher; key r; sleep 2; shot 20-kiste-nachher; xdotool keydown Shift_R; sleep 0.3; key r; xdotool keyup Shift_R; sleep 2; shot 20-kiste-shift; key Escape; cmd "/setblock ~ ~ ~1 minecraft:air"; cmd "/gamemode creative"
cmd "/tp @s ~ ~ ~ 0 15"; cmd "/item replace entity @s weapon.offhand with minecraft:totem_of_undying"; cmd "/item replace entity @s weapon.mainhand with minecraft:netherite_sword"; cmd "/summon minecraft:cow ~ ~ ~2 {NoAI:1b}"; sleep 1; key F1; shot 18-kuh
xdotool click 1; sleep 0.12; shot 18-treffer; for i in 1 2 3; do sleep 0.7; xdotool click 1; sleep 0.1; shot 18-kill-$i; done; sleep 1; key F1; key F5
key F3; sleep 1; shot 13-f3; key F3
grep -iE "error|exception|mixin.*fail" shots/log.txt | head -40 > shots/fehler.txt; pkill java; exit 0
