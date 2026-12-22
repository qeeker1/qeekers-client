#!/bin/bash
# Übersetzt den fertigen 1.21.11-Quelltext in die offiziellen Mojang-Namen (Grundlage für 26.x) und zeigt ihn im Log.
export JAVA_HOME=$JAVA_HOME_21_X64; export PATH=$JAVA_HOME/bin:$PATH
python3 tools/mods.py 1.21.11 && cd mods-build/1.21.11 && gradle migrateMappings --mappings "net.minecraft:mappings:1.21.11" 2>&1 | tail -15
ls; find . -path '*remapped*' -name '*.java' | sort | while read f; do echo "@@@ $f"; cat "$f"; done; echo "@@@ ende"
cd ../..; for v in 1.21.2 1.21.4 1.21.5 1.21.6 1.21.8; do python3 - $v <<'PY'
import sys,re
sys.path.insert(0,'tools'); import mods
v=sys.argv[1]; mods.ALLE[v]=("neu",1); mods.sources=lambda x,_s=mods.sources:(mods.Src(),{"client":[]},None)
mods.make(v)
PY
(cd mods-build/$v; mkdir -p src/main/java/x; echo 'package x; class X{}' > src/main/java/x/X.java; gradle compileJava 2>&1 | grep -i "error\|wrong\|FAILED" | head -3)
J=$(find ~/.gradle/caches/fabric-loom mods-build/$v/.gradle -name "minecraft-merged*$v*.jar" | grep -v "intermediary\|sources\|noapi" | head -1); echo "@@@ jar $v $J"
[ -n "$J" ] && KLY='^net/minecraft/(client/(MinecraftClient|gui/(DrawContext|hud/InGameHud|screen/(Screen|TitleScreen|multiplayer/ConnectScreen|ingame/InventoryScreen)|widget/(ClickableWidget|ButtonWidget))|gl/RenderPipelines|util/(SkinTextures|InputUtil|math/MatrixStack)|input/[A-Za-z]+|texture/(NativeImage|NativeImageBackedTexture|AbstractTexture|TextureManager)|sound/PositionedSoundInstance|network/(AbstractClientPlayerEntity|ClientPlayNetworkHandler|ClientCommonNetworkHandler)|resource/DefaultResourcePackBuilder|render/(RenderLayer(\$[A-Za-z]+)*|RenderPhase(\$[A-Za-z]+)?|SkyRendering|WorldRenderer|BackgroundRenderer|Fog|fog/[A-Za-z]+|VertexConsumer|VertexConsumerProvider|BufferBuilder|Tessellator|VertexFormats|VertexFormat(\$DrawMode)?|BufferRenderer|Camera|GameRenderer|LightmapTextureManager|OverlayTexture|block/entity/[Z]|entity/(PlayerEntityRenderer|LivingEntityRenderer|EntityRenderDispatcher|EntityRenderer|feature/(FeatureRenderer|FeatureRendererContext|CapeFeatureRenderer|ElytraFeatureRenderer)|state/(EntityRenderState|LivingEntityRenderState|BipedEntityRenderState|PlayerEntityRenderState)|model/(BipedEntityModel|PlayerEntityModel|ElytraEntityModel|PlayerCapeModel|EntityModel)))|model/(Model|ModelPart))|resource/DefaultResourcePackBuilder|network/packet/CustomPayload(\$[A-Za-z0-9]+)?|entity/player/SkinTextures|util/AssetInfo(\$[A-Za-z]+)?)\.class$|^com/mojang/blaze3d/(systems/RenderSystem|vertex/VertexFormat(\$[A-Za-z]+)?|pipeline/RenderPipeline)\.class$'
[ -n "$J" ] && { echo "@@@ $v api"; javap -p -cp "$J" $(unzip -Z1 "$J" '*.class' | grep -E "$KLY" | sed 's/\.class$//; s#/#.#g') 2>/dev/null | grep -vE 'lambda\$|^Compiled from|^}|access\$|method_[0-9]+|field_[0-9]+' | sed 's/net\.minecraft\./nm./g; s/com\.mojang\.blaze3d\./bz./g; s/java\.\(lang\|util\)\.//g'; }
done
