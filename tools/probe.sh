#!/bin/bash
# Fragt gezielt Bauteile neuer Versionen ab (nur Log): NEU="26.3 26.4"
M=$(curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
for v in $NEU; do
  curl -s $(curl -s $(echo "$M" | jq -r --arg v $v '.versions[]|select(.id==$v)|.url') | jq -r .downloads.client.url) -o /tmp/$v.jar
  echo "@@@ $v"; javap -p -c -cp /tmp/$v.jar net.minecraft.client.gui.screens.inventory.InventoryScreen | grep -E "invoke.*(ntity|Mouse|layer)" | sort -u | cut -c1-400
  mkdir -p /tmp/x$v; (cd /tmp/x$v; unzip -qo /tmp/$v.jar 'net/minecraft/client/gui/*'; for f in $(grep -rl "FollowsMouse\|GuiEntityRender" . | sed 's/\.class//; s#^\./##' | head -20); do echo "## $f"; javap -p -cp /tmp/$v.jar "${f//\//.}" | grep -iE "followsMouse|entity.*(int|float)" | cut -c1-400; done)
done
