"""Baut aus den zwei Grundlagen (mod/ = alte Zeichentechnik, mod-1.21.11/ = neue) je Minecraft-Version ein fertiges Gradle-Projekt.
python3 tools/mods.py            -> alle Versionen nach mods-build/<version>/
python3 tools/mods.py 1.21.1 …   -> nur diese
Danach: gradle -p mods-build/<version> build"""
import json, os, re, shutil, subprocess, sys, urllib.request

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
OUT = os.path.join(ROOT, "mods-build")
PK = "net/qeekers/client/"
# Version -> (Grundlage, Yarn-Build)
ALLE = {"1.20.2": ("alt", 4), "1.20.3": ("alt", 1), "1.20.4": ("alt", 3), "1.20.5": ("mittel", 1), "1.20.6": ("mittel", 3), "1.21": ("mittel", 9), "1.21.1": ("mittel", 3),
        "1.21.9": ("neu", 1), "1.21.10": ("neu", 3), "1.21.11": ("neu", 6)}
MOD_VERSION = re.search(r"mod_version=(\S+)", open(os.path.join(ROOT, "mod-1.21.11", "gradle.properties")).read()).group(1)
num = lambda v: tuple(int(x) for x in (v + ".0").split(".")[:3])


def rd(p): return open(p, encoding="utf-8").read()


def wr(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(s)


def fabric_api(v):
    try:
        x = urllib.request.urlopen("https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/maven-metadata.xml", timeout=30).read().decode()
        return [a for a in re.findall(r"<version>([^<]+)</version>", x) if a.endswith("+" + v)][-1]
    except Exception: return None


def yarn(v, build):
    try: return json.loads(urllib.request.urlopen(f"https://meta.fabricmc.net/v2/versions/yarn/{v}", timeout=30).read())[0]["version"]
    except Exception: return f"{v}+build.{build}"


class Src(dict):
    """Pfad -> Quelltext; sub() bricht ab, wenn eine Stelle nicht mehr passt."""
    def sub(self, f, *pairs, need=True):
        for a, b in pairs:
            assert not need or a in self[PK + f], f"{f}: nicht gefunden: {a[:70]}"
            self[PK + f] = self[PK + f].replace(a, b)
    def everywhere(self, a, b):
        for k in self: self[k] = self[k].replace(a, b)


def load(*dirs):
    s = Src()
    for d in dirs:
        for r, _, fs in os.walk(d):
            for f in fs: p = os.path.join(r, f); s[os.path.relpath(p, d).replace(os.sep, "/")] = rd(p)
    return s


AW = """accessWidener v2 named
accessible class net/minecraft/client/render/RenderLayer$MultiPhase
accessible class net/minecraft/client/render/RenderLayer$MultiPhaseParameters
accessible class net/minecraft/client/render/RenderLayer$MultiPhaseParameters$Builder
accessible class net/minecraft/client/render/RenderPhase$TextureBase
accessible class net/minecraft/client/render/RenderPhase$Texture
accessible method net/minecraft/client/render/RenderLayer of (Ljava/lang/String;ILcom/mojang/blaze3d/pipeline/RenderPipeline;Lnet/minecraft/client/render/RenderLayer$MultiPhaseParameters;)Lnet/minecraft/client/render/RenderLayer$MultiPhase;
accessible method net/minecraft/client/render/RenderLayer$MultiPhaseParameters$Builder texture (Lnet/minecraft/client/render/RenderPhase$TextureBase;)Lnet/minecraft/client/render/RenderLayer$MultiPhaseParameters$Builder;
accessible method net/minecraft/client/render/RenderLayer$MultiPhaseParameters$Builder build (Z)Lnet/minecraft/client/render/RenderLayer$MultiPhaseParameters;
"""


def sources(v):
    art, _ = ALLE[v]; n = num(v)
    old, new = os.path.join(ROOT, "mod", "src", "main", "java"), os.path.join(ROOT, "mod-1.21.11", "src", "main", "java")
    mix = json.loads(rd(os.path.join(ROOT, "mod" if art != "neu" else "mod-1.21.11", "src/main/resources/qeekers.mixins.json"))); aw = None
    CR = "cosmetics/CosmeticsFeatureRenderer.java"
    if art == "neu":
        subprocess.run([sys.executable, os.path.join(ROOT, "mod-1.21.11", "sync.py")], check=True, stdout=subprocess.DEVNULL)
        s = load(os.path.join(ROOT, "mod-1.21.11", "gen"), new)
        if n < (1, 21, 11):
            aw = AW
            s.everywhere("PositionedSoundInstance.ui(", "PositionedSoundInstance.master(")
            s.sub(CR, ("RenderLayers.entityTranslucent(", "RenderLayer.getEntityTranslucent("), ("RenderLayers.entityCutoutNoCull(", "RenderLayer.getEntityCutoutNoCull("), ("RenderLayers.eyes(", "RenderLayer.getEyes("),
                  ("import net.minecraft.client.render.RenderLayers;", "import net.minecraft.client.render.RenderLayer;"), ("        @Override public VertexConsumer lineWidth(float w) { d.lineWidth(w); return this; }\n", ""))
            c = s[PK + "CapeManager.java"]; s[PK + "CapeManager.java"] = re.sub(r"\(\(net\.qeekers\.client\.mixin\.AbstractTextureAccessor\) tex\)\.qeekers\$sampler\(.*?LINEAR\)\);", "tex.setFilter(true, false);", c)
            del s[PK + "mixin/AbstractTextureAccessor.java"]; mix["client"].remove("AbstractTextureAccessor")
            s.sub("sky/Skies.java", ("import net.minecraft.client.render.RenderSetup;\n", "import net.minecraft.client.render.RenderPhase;\n"),
                  ('RenderLayer.of("qeekers_sky_" + k,', 'RenderLayer.of("qeekers_sky_" + k, 1536, RenderPipelines.POSITION_TEX_COLOR_END_SKY,'),
                  ('RenderSetup.builder(RenderPipelines.POSITION_TEX_COLOR_END_SKY).texture("Sampler0", sky.texture()).build()', "RenderLayer.MultiPhaseParameters.builder().texture(new RenderPhase.Texture(sky.texture(), false)).build(false)"))
            s.sub("mixin/SkyRenderingMixin.java", ("qeekers$sky(int color, CallbackInfo ci)", "qeekers$sky(float r, float g, float b, CallbackInfo ci)"))
            s.sub("mixin/FogRendererMixin.java", ("float darkness, CallbackInfoReturnable", "float darkness, boolean thick, CallbackInfoReturnable"))
        return s, mix, aw
    s = load(old)
    if n < (1, 20, 3): s.sub("ui/QeekersTitleScreen.java", ("import net.minecraft.client.gui.screen.multiplayer.ConnectScreen;", "import net.minecraft.client.gui.screen.ConnectScreen;"))
    if art == "alt": return s, mix, aw
    # ab 1.20.5: neue Netzwerk-Pakete, Himmel mit Matrix statt MatrixStack
    for f in ("emotes/EmotePayload.java", "emotes/EmoteNet.java", "mixin/ClientPlayNetworkHandlerMixin.java", "mixin/CustomPayloadCodecMixin.java", "QeekersClient.java"): s[PK + f] = rd(os.path.join(new, PK + f))
    del s[PK + "mixin/CustomPayloadReadMixin.java"]; mix["client"][mix["client"].index("CustomPayloadReadMixin")] = "CustomPayloadCodecMixin"
    s.sub("ui/QeekersTitleScreen.java", ("ServerAddress.parse(SERVER), info, false)", "ServerAddress.parse(SERVER), info, false, null)"))
    s.sub("mixin/WorldRendererSkyMixin.java", ("renderSky(Lnet/minecraft/client/util/math/MatrixStack;Lorg/joml/Matrix4f;F", "renderSky(Lorg/joml/Matrix4f;Lorg/joml/Matrix4f;F"),
          ("qeekers$sky(MatrixStack matrices, Matrix4f projection", "qeekers$sky(Matrix4f view, Matrix4f projection"), ("        Skies.draw(sky, matrices);", "        MatrixStack matrices = new MatrixStack();\n        matrices.multiplyPositionMatrix(view);\n        Skies.draw(sky, matrices);"))
    s.sub("mixin/PlayerEntityRendererMixin.java", ("MatrixStack;FFF)V", "MatrixStack;FFFF)V"), ("float age, float bodyYaw, float tickDelta, CallbackInfo", "float age, float bodyYaw, float tickDelta, float scale, CallbackInfo"))
    if n >= (1, 21, 0):
        s.everywhere("new Identifier(", "Identifier.of(")
        s.sub("sky/Skies.java", ("import net.minecraft.client.render.CameraSubmersionType;", "import net.minecraft.block.enums.CameraSubmersionType;"), ("BufferBuilder b = Tessellator.getInstance().getBuffer();\n        b.begin(", "BufferBuilder b = Tessellator.getInstance().begin("), (".next();", ";"))
        s.sub("mixin/InGameHudMixin.java", ("qeekers$hud(DrawContext ctx, float tickDelta,", "qeekers$hud(DrawContext ctx, net.minecraft.client.render.RenderTickCounter tick,"))
        s.sub(CR, (".next();", ";"), ("+ n, cr, cg, cb, ca, q[o + 3]", "+ n, argb, q[o + 3]"), ("float s = lit ? pk : 1f, cr = q[p + 23] * s, cg = q[p + 24] * s, cb = q[p + 25] * s, ca = q[p + 26];", "float s = lit ? pk : 1f; int argb = (int) (q[p + 26] * 255) << 24 | (int) (q[p + 23] * s * 255) << 16 | (int) (q[p + 24] * s * 255) << 8 | (int) (q[p + 25] * s * 255);"), ("OverlayTexture.DEFAULT_UV, 1f, 1f, 1f, ov.strength());", "OverlayTexture.DEFAULT_UV, Math.round(ov.strength() * 255) << 24 | 0xFFFFFF);"), ("OverlayTexture.DEFAULT_UV, 1f, 1f, 1f, 1f);", "OverlayTexture.DEFAULT_UV, 0xFFFFFFFF);"))
        c = s[PK + CR]; a = c.index("        @Override\n        public void vertex(float x, float y, float z, float red"); b = c.index("        @Override public VertexConsumer color(int r, int g")
        c = c[:a] + "        @Override public VertexConsumer vertex(float x, float y, float z) { px = x; py = y; pz = z; d.vertex(x, y, z); return this; }\n        @Override public VertexConsumer color(int argb) { return color(argb >> 16 & 255, argb >> 8 & 255, argb & 255, argb >>> 24); }\n" + c[b:]
        for z in ("        @Override public void next() { d.next(); }\n", "        @Override public void next() { d; }\n", "        @Override public void fixedColor(int r, int g, int b, int a) { d.fixedColor(r, g, b, a); }\n", "        @Override public void unfixColor() { d.unfixColor(); }\n"): c = c.replace(z, "")
        s[PK + CR] = c
    return s, mix, aw


def make(v):
    art, build = ALLE[v]; d = os.path.join(OUT, v); shutil.rmtree(d, ignore_errors=True)
    s, mix, aw = sources(v)
    for k, t in s.items(): wr(os.path.join(d, "src/main/java", k), t)
    res = os.path.join(d, "src/main/resources"); java = 17 if num(v) < (1, 20, 5) else 21
    mix["compatibilityLevel"] = f"JAVA_{java}"; wr(os.path.join(res, "qeekers.mixins.json"), json.dumps(mix, indent=2))
    f = json.loads(rd(os.path.join(ROOT, "mod/src/main/resources/fabric.mod.json"))); f["depends"] = {"fabricloader": ">=0.15.0", "minecraft": v, "java": f">={java}"}
    if aw: f["accessWidener"] = "qeekers.accesswidener"; wr(os.path.join(res, "qeekers.accesswidener"), aw)
    wr(os.path.join(res, "fabric.mod.json"), json.dumps(f, indent=2, ensure_ascii=False))
    api = fabric_api(v); uses = "PayloadTypeRegistry" in s.get(PK + "emotes/EmoteNet.java", "")
    if uses and not api: raise SystemExit(f"{v}: Fabric API nicht gefunden")
    wr(os.path.join(d, "settings.gradle"), rd(os.path.join(ROOT, "mod-1.21.11/settings.gradle")))
    wr(os.path.join(d, "gradle.properties"), "org.gradle.jvmargs=-Xmx3G\n")
    wr(os.path.join(d, "build.gradle"), f"""plugins {{ id 'fabric-loom' version '1.14.10' }}
version = '{MOD_VERSION}+mc{v}'
group = 'net.qeekers'
base {{ archivesName = 'qeekers-client' }}
{"loom { accessWidenerPath = file('src/main/resources/qeekers.accesswidener') }" if aw else ""}
dependencies {{
    minecraft 'com.mojang:minecraft:{v}'
    mappings 'net.fabricmc:yarn:{yarn(v, build)}:v2'
    modImplementation 'net.fabricmc:fabric-loader:0.18.4'
    {"modCompileOnly 'net.fabricmc.fabric-api:fabric-api:" + api + "'" if uses else ""}
    {"if (project.hasProperty('mitApi')) modLocalRuntime 'net.fabricmc.fabric-api:fabric-api:" + api + "'" if api else ""}
}}
processResources {{
    inputs.property 'version', project.version
    from('../../mod/src/main/resources') {{ exclude 'fabric.mod.json', 'qeekers.mixins.json' }}
    from('../../launcher/resources/cosmetics.json') {{ into 'assets/qeekers' }}
    from('../../launcher/resources/emotes.json') {{ into 'assets/qeekers' }}
    from('../../launcher/resources/cosmetics/tex') {{ into 'assets/qeekers/textures/cosmetics' }}
    filesMatching('fabric.mod.json') {{ expand 'version': project.version }}
}}
tasks.withType(JavaCompile).configureEach {{ it.options.release = {java} }}
""")
    print(v, art, len(s), "Dateien", "Fabric API", api)


if __name__ == "__main__":
    for v in sys.argv[1:] or ALLE: make(v)
