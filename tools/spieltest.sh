#!/bin/bash
# Startet Minecraft (Entwickler-Modus) auf einem unsichtbaren Bildschirm und fotografiert Startbildschirm, Menü und Himmel.
M=${1:-mod}; ARGS="${@:2}"
mkdir -p shots $M/run/config
printf 'onboardAccessibility:false\ntutorialStep:none\nskipMultiplayerWarning:true\nguiScale:2\nrenderDistance:6\nsoundCategory_master:0.2\npauseOnLostFocus:false\nlang:de_de\n' > $M/run/options.txt
echo '{"sky":"galaxie","menuSky":"sternennacht","titleScreen":true,"ownCosmetics":true,"otherCosmetics":true,"capes":true,"hudFps":true,"hudCoords":true}' > $M/run/config/qeekers-client.json
export DISPLAY=:9 LIBGL_ALWAYS_SOFTWARE=1
Xvfb :9 -screen 0 854x480x24 +extension GLX & sleep 2; openbox & sleep 1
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
for i in $(seq 1 90); do sleep 5; grep -q "Sound engine started\|OpenAL initialized\|Created: .*textures/atlas/gui" shots/log.txt && break; grep -q "BUILD FAILED" shots/log.txt && exit 1; done
sleep 25; { xwininfo -root -tree; xwininfo -all -name "$(xdotool search --name Minecraft getwindowname 2>/dev/null | tail -1)"; for p in $(pgrep java); do jstack $p | grep -A25 "Render thread"; done; } > shots/fenster.txt 2>&1
shot() { import -window root "shots/$1.png"; }
W=$(xdotool search --name "Minecraft" | tail -1); xdotool windowactivate $W; xdotool windowmove $W 0 0; xdotool windowsize $W 854 480; sleep 3
click() { xdotool mousemove $1 $2; sleep 0.4; xdotool click 1; sleep 1.5; }
key() { xdotool keydown $1; sleep 0.25; xdotool keyup $1; sleep 1.5; }
shot 1-start; key Shift_R; shot 2-menue-start; key Escape
xdotool getwindowgeometry $W
click 427 226; sleep 3; shot 3-welt-erstellen          # Einzelspieler
click 270 452; sleep 70; shot 4-welt
wear() { echo $1 > /tmp/outfit; key Shift_R; click 350 50; click 690 147; sleep 2; shot $2-menue; key Escape; sleep 1; }
key F5; shot 5-hinten; key F5; shot 6-vorne
wear "sky-dragon shark-hood nine-tails" 7; shot 7-vorne
key F5; key F5; shot 7-hinten
wear "seraph-wings shard-crown neon-suit-cyan buddy-capybara" 8; shot 8-hinten; key F5; shot 8-vorne
wear "black-hole aura-koi shadow-hood overlay-galaxy" 9; shot 9-vorne; key F5; key F5; shot 9-hinten
echo angel-wings gold-halo > /tmp/outfit; key Shift_R; click 350 50; click 690 147; sleep 2; key Escape; key F5
emote() { key Shift_R; click 520 50; [ -n "$5" ] && shot $5; xdotool mousemove $1 $2; sleep 0.4; xdotool click 1; for n in 1 2 3; do sleep $4; shot $3-$n; done; xdotool keydown space; sleep 0.3; xdotool keyup space; sleep 1; }
emote 521 203 11-headspin 0.7 10-emotes; emote 717 155 12-geist 0.8; emote 717 251 13-jumpstyle 0.6; emote 128 251 14-hueft 0.9
grep -iE "error|exception|mixin.*fail" shots/log.txt | head -40 > shots/fehler.txt; pkill java; exit 0
