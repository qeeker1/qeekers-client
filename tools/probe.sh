#!/bin/bash
# Hilfe beim Portieren: Bauteile der 26er-Versionen (nur Log). NEU='["26.1"]'
M=$(curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
for v in $(echo "$NEU" | jq -r '.[]'); do
  echo "@@@ $v"; J=/tmp/$v.jar; curl -s $(curl -s $(echo "$M" | jq -r --arg v $v '.versions[]|select(.id==$v)|.url') | jq -r .downloads.client.url) -o $J
  unzip -l $J | grep -oE "net/minecraft/client/.*(InHand|FirstPerson|SlotWidget|ItemActivation)[A-Za-z]*\.class" | grep -v '\$'
  for k in $(unzip -l $J | grep -oE "net/minecraft/client/.*(InHandRenderer|FirstPerson[A-Za-z]*|SlotWidget)\.class" | grep -v '\$' | sed 's/\.class//; s#/#.#g'); do echo "## $k"; javap -p -cp $J $k | grep "(" | sed 's/net\.minecraft\.//g' | cut -c1-420; done
  echo "## ItemStack"; javap -cp $J net.minecraft.world.item.ItemStack | grep -E "amag|Foil|getEnchantments|isEmpty|getItem\(|getHoverName" | cut -c1-200
  echo "## LivingEntity"; javap -cp $J net.minecraft.world.entity.LivingEntity | grep -E "getItemBySlot|getHealth\(|isDeadOrDying|deathTime" | cut -c1-200
  echo "## Entity"; javap -cp $J net.minecraft.world.entity.Entity | grep -E "getX\(\)|getEyeHeight\(\)|getBbHeight|fallDistance|onGround\(\)" | cut -c1-200
  echo "## ParticleTypes"; javap -cp $J net.minecraft.core.particles.ParticleTypes | grep -E " (HEART|ELECTRIC_SPARK|FLAME|SOUL|TOTEM_OF_UNDYING|FIREWORK|CLOUD|END_ROD|SNOWFLAKE|HAPPY_VILLAGER|SOUL_FIRE_FLAME|CHERRY_LEAVES|CRIT|ENCHANTED_HIT|PORTAL);" | cut -c1-160
  echo "## Items"; for i in $(echo "TOTEM_OF_UNDYING DIAMOND_CHESTPLATE SPYGLASS NETHER_STAR MACE"); do :; done; javap -cp $J net.minecraft.world.item.Items | grep -E " (TOTEM_OF_UNDYING|DIAMOND_CHESTPLATE|SPYGLASS|MACE|END_CRYSTAL|ELYTRA|NETHERITE_SWORD|NETHERITE_LEGGINGS|CHEST|REDSTONE|RED_DYE|BARRIER|LIGHTNING_ROD);" | cut -c1-120
  echo "## overlay"; mkdir -p /tmp/x$v; (cd /tmp/x$v; unzip -qo $J 'net/minecraft/client/renderer/*' 'net/minecraft/client/*.class'; grep -rl "overlayTexture" . | head; javap -p -c -cp $J net.minecraft.client.renderer.GameRenderer | grep -B3 "overlayTexture" | cut -c1-200 | head -30)
  echo "## Screen"; javap -cp $J net.minecraft.client.gui.screens.Screen | grep -iE "scroll|mouseClicked|hasControl" | cut -c1-200; javap -cp $J net.minecraft.client.gui.components.events.ContainerEventHandler | grep -iE "scroll|mouseClicked" | cut -c1-200
  echo "## drop"; javap -p -c -cp $J net.minecraft.client.Minecraft | grep -A12 "keyDrop" | cut -c1-200 | head -30
done
