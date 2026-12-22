#!/bin/bash
# Startet Minecraft (Entwickler-Modus) auf einem unsichtbaren Bildschirm und fotografiert Startbildschirm, Menü und Himmel.
mkdir -p shots mod/run/config
printf 'onboardAccessibility:false\ntutorialStep:none\nskipMultiplayerWarning:true\nguiScale:2\nrenderDistance:6\nsoundCategory_master:0.0\npauseOnLostFocus:false\nlang:de_de\n' > mod/run/options.txt
echo '{"sky":"galaxie","menuSky":"sternennacht","titleScreen":true,"ownCosmetics":true,"otherCosmetics":true,"capes":true,"hudFps":true,"hudCoords":true}' > mod/run/config/qeekers-client.json
export DISPLAY=:9 LIBGL_ALWAYS_SOFTWARE=1
Xvfb :9 -screen 0 854x480x24 +extension GLX & sleep 2; openbox & sleep 1
(cd mod && gradle runClient --no-daemon > ../shots/log.txt 2>&1) &
for i in $(seq 1 90); do sleep 5; grep -q "Sound engine started\|OpenAL initialized\|Created: .*textures/atlas/gui" shots/log.txt && break; grep -q "BUILD FAILED" shots/log.txt && exit 1; done
sleep 25; shot() { import -window root "shots/$1.png"; }
W=$(xdotool search --name "Minecraft" | tail -1); xdotool windowactivate $W; xdotool windowmove $W 0 0; xdotool windowsize $W 854 480; sleep 3
click() { xdotool mousemove $1 $2; sleep 0.4; xdotool click 1; sleep 1.5; }
key() { xdotool keydown $1; sleep 0.25; xdotool keyup $1; sleep 1.5; }
shot 1-start; key Shift_R; shot 2-menue-start; key Escape
xdotool getwindowgeometry $W
click 427 226; sleep 3; shot 3-welt-erstellen          # Einzelspieler
click 270 452; sleep 70; shot 4-welt                    # Welt erstellen
for i in 1 2 3; do xdotool mousemove_relative -- 0 -70; sleep 0.3; done; sleep 2; shot 5-himmel
key Shift_R; shot 6-menue-himmel; click 750 90; shot 6b-polarlicht; key Escape; shot 6c-polarlicht; key Shift_R; click 750 200; key Escape; shot 6d-sakura; key Shift_R
click 350 50; shot 7-menue-cosmetics; click 520 50; shot 8-menue-emotes; click 690 50; shot 9-menue-anzeige; key Escape
key F5; key F5; xdotool mousemove_relative -- 300 -60; sleep 2; shot 10-spieler
grep -iE "error|exception|mixin.*fail" shots/log.txt | head -40 > shots/fehler.txt; pkill java; exit 0
