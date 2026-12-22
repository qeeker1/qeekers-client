#!/bin/bash
# Fragt gezielt Bauteile neuer Versionen ab (nur Log): NEU="26.3 26.4"
M=$(curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
for v in $NEU; do
  curl -s $(curl -s $(echo "$M" | jq -r --arg v $v '.versions[]|select(.id==$v)|.url') | jq -r .downloads.client.url) -o /tmp/$v.jar
  echo "@@@ $v"; javap -p -cp /tmp/$v.jar net.minecraft.client.gui.screens.inventory.InventoryScreen 'net.minecraft.network.protocol.common.custom.CustomPacketPayload$1' | grep -iE "entity|codec"
done
