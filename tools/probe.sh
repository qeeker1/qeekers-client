#!/bin/bash
# Fragt gezielt Bauteile der neuen Versionen ab (nur Log)
M=$(curl -s https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
for v in 26.1 26.2 26.3 26.4; do
  curl -s $(curl -s $(echo "$M" | jq -r --arg v $v '.versions[]|select(.id==$v)|.url') | jq -r .downloads.client.url) -o /tmp/$v.jar
  echo "@@@ $v api"
  javap -p -cp /tmp/$v.jar $(unzip -Z1 /tmp/$v.jar '*.class' | grep -E '^(net/minecraft/util/LightCoordsUtil|net/minecraft/client/gui/(Gui|Hud)|net/minecraft/client/gui/components/DebugScreenOverlay|net/minecraft/client/(Options|Camera|MouseHandler|KeyboardHandler)|net/minecraft/client/renderer/texture/[A-Za-z]+|net/minecraft/client/renderer/(StagedVertexBuffer|MappableRingBuffer|DynamicUniforms|RenderPipelines|GuiPipeline)(\$[A-Za-z]+)?|net/minecraft/client/renderer/state/level/SkyRenderState|com/mojang/renderpearl/api/(commands|buffers|textures|pipeline|device)/[A-Za-z]+|com/mojang/blaze3d/(systems|buffers|textures|pipeline)/[A-Za-z]+|com/mojang/blaze3d/platform/InputConstants|com/mojang/blaze3d/vertex/(MeshData|MeshData\$DrawState)|net/minecraft/world/level/dimension/BuiltinDimensionTypes|net/minecraft/network/protocol/common/custom/CustomPacketPayload\$1|net/minecraft/client/gui/components/events/GuiEventListener|net/minecraft/client/gui/pip/[Z]|net/minecraft/client/gui/render/GuiPipeline|net/minecraft/client/gui/[A-Za-z]*Pipeline[A-Za-z]*|net/minecraft/client/model/object/[a-z]+/ElytraModel)\.class$' | sed 's/\.class$//; s#/#.#g') 2>/dev/null | grep -vE 'lambda\$|^Compiled|^}|access\$' | sed 's/net\.minecraft\./nm./g; s/com\.mojang\.blaze3d\./bz./g; s/java\.\(lang\|util\)\.//g'
  echo "@@@ $v rufe"
  for c in net.minecraft.client.renderer.SkyRenderer net.minecraft.client.renderer.fog.FogRenderer; do javap -p -c -cp /tmp/$v.jar $c | grep -E '^  [a-z].*\(|invoke|getstatic' | sed 's/^ *[0-9]*: //; s/ #[0-9]*,* *[0-9]* *//' | grep -E "renderEndSky|renderSkyDisc|void render\(|void prepare\(|computeFog|setupFog|buildEndSky|<init>|renderDark" -A34 | head -330; done
  echo "@@@ $v bildschirm"; javap -p -c -cp /tmp/$v.jar net.minecraft.client.gui.screens.PauseScreen net.minecraft.client.gui.screens.DeathScreen net.minecraft.client.gui.screens.options.OptionsScreen | grep -E 'invoke.*(etScreen|forUI)|getfield.*[gG]ui' | sort | uniq -c | head -12
  javap -p -constants -cp /tmp/$v.jar com.mojang.blaze3d.platform.InputConstants | grep -E 'RSHIFT|KEY_B |KEY_ESC|KEY_1 |KEY_0 |KEY_LSHIFT'
  unzip -Z1 /tmp/$v.jar '*.class' | grep -iE 'DynamicTexture|LightCoord|FogType|EmptyTexture|NativeImage' | head -20
done
