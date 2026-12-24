#!/bin/bash
# Hilfe beim Portieren: Methoden der Bauteile je Version (nur Log). NEU='["1.20.2","26.1"]'
M=$(curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
for v in $(echo "$NEU" | tr -d '[]",' ); do :; done
for v in $(echo "$NEU" | jq -r '.[]'); do
  echo "@@@ $v"
  if [[ $v == 26* ]]; then
    J=/tmp/$v.jar; curl -s $(curl -s $(echo "$M" | jq -r --arg v $v '.versions[]|select(.id==$v)|.url') | jq -r .downloads.client.url) -o $J
    K="client.multiplayer.MultiPlayerGameMode client.player.LocalPlayer client.renderer.ItemInHandRenderer client.renderer.GameRenderer client.renderer.texture.OverlayTexture client.renderer.texture.DynamicTexture client.renderer.entity.ItemEntityRenderer client.renderer.entity.EndCrystalRenderer client.gui.screens.inventory.AbstractContainerScreen client.particle.ParticleEngine client.gui.Gui client.gui.Hud"
    N=net.minecraft.
  else
    python3 tools/mods.py $v >/dev/null; for n in 1 2 3; do gradle -q -p mods-build/$v compileJava >/tmp/g.txt 2>&1; J=$(find mods-build/$v/.gradle ~/.gradle/caches/fabric-loom -name "minecraft-merged*$v*.jar" ! -name "*sources*" ! -name "*intermediary*" 2>/dev/null | grep -v "/$v/minecraft-merged.jar" | xargs -r ls -t | head -1); [ -n "$J" ] && break; sleep 30; done
    echo "jar $J"
    K="client.network.ClientPlayerInteractionManager client.network.ClientPlayerEntity client.render.item.HeldItemRenderer client.render.GameRenderer client.render.OverlayTexture client.texture.NativeImageBackedTexture client.render.entity.ItemEntityRenderer client.render.entity.EndCrystalEntityRenderer client.gui.screen.ingame.HandledScreen client.particle.ParticleManager client.texture.NativeImage"
    N=net.minecraft.
  fi
  if [[ $v == 26* ]]; then   # fürs Sortieren
    javap -p -cp "$J" net.minecraft.client.multiplayer.MultiPlayerGameMode | grep -iE "container|inventory|click" | sed 's/^/  GM /'
    javap -p -cp "$J" net.minecraft.world.inventory.AbstractContainerMenu | grep -iE "carried|containerId|clicked|slots" | sed 's/^/  ACM /'
    javap -p -cp "$J" net.minecraft.world.inventory.Slot | grep -E "index|public" | sed 's/^/  SLOT /'
    javap -p -cp "$J" net.minecraft.world.item.ItemStack | grep -E "boolean matches|copyWithCount|getMaxStackSize|getHoverName| getCount" | sed 's/^/  IS /'
    javap -p -cp "$J" net.minecraft.world.level.block.Block net.minecraft.world.level.block.state.BlockBehaviour net.minecraft.world.level.material.MapColor | grep -iE "defaultMapColor| col;|getBlock" | sed 's/^/  MC /'
    javap -p -cp "$J" net.minecraft.client.gui.screens.recipebook.RecipeBookComponent | grep -E "isVisible" ; unzip -l "$J" | grep -E "screens/inventory/(InventoryScreen|ContainerScreen|ShulkerBoxScreen|AbstractRecipeBookScreen|SlotWidget)|components/(EditBox|inventory/SlotWidget)|core/registries/BuiltInRegistries.class|world/inventory/(ClickType|ContainerInput)\.class"
    continue
  fi
  for k in $K; do
    echo "## $k"
    javap -p -cp "$J" $N$k 2>/dev/null | grep -E "attack|drop\(|dropSelected|irstPersonItem|ArmWithItem|loatingItem|ItemActivation|render\(|submit\(|getOverlay|exture;|Slot\(|addParticle|createParticle|upload\(|getImage|getPixels|setColor|setPixel" | sed 's/net\.minecraft\.//g; s/^ */  /' | cut -c1-420
    [[ $k == *OverlayTexture ]] && javap -p -c -cp "$J" $N$k | grep -E "ldc|invoke|sipush|bipush" | sed 's/net\/minecraft\///g; s/^ */    /' | cut -c1-200 | head -30
  done
done
