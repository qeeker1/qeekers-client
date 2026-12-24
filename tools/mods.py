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
        "1.21.2": ("zwischen", 1), "1.21.3": ("zwischen", 2), "1.21.4": ("zwischen", 8), "1.21.5": ("zwischen", 1), "1.21.6": ("zwischen", 1), "1.21.7": ("zwischen", 8), "1.21.8": ("zwischen", 1),
        "1.21.9": ("neu", 1), "1.21.10": ("neu", 3), "1.21.11": ("neu", 6),
        # ab hier Mojangs eigene Namen statt Yarn, Java 25
        **{v: ("moj", 0) for v in ("26.1", "26.1.1", "26.1.2", "26.2", "26.3", "26.4", "26.4.1")}}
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


def zwischen(v):
    """1.21.2 bis 1.21.8: Oberfläche und Netzwerk wie 1.21.1, Figuren schon mit Render-Zustand wie 1.21.9."""
    n = num(v); s, _, _ = sources("1.21.1"); neu, mix, aw = sources("1.21.10"); CR = "cosmetics/CosmeticsFeatureRenderer.java"; M = "mixin/"
    for f in ("PlayerEntityModelEmoteMixin", "CapeFeatureRendererMixin", "WorldRendererSkyMixin", "BackgroundRendererMixin"): del s[PK + M + f + ".java"]
    for f in (CR, M + "BipedModelEmoteMixin.java", M + "PlayerEntityRendererMixin.java", M + "ElytraFeatureRendererMixin.java", M + "ElytraEntityModelMixin.java", M + "PlayerCapeModelMixin.java", M + "SkyRenderingMixin.java", M + "FogRendererMixin.java", M + "GameRendererFovMixin.java"): s[PK + f] = neu[PK + f]
    # Figuren: sofort zeichnen statt Aufträge sammeln
    c = s[PK + CR]
    c = re.sub(r"queue(?:\.getBatchingQueue\(\d\))?\.submitCustom\(matrices, ([^;]*?), \(e, vc\) -> emit\(vc, (.*?)\)\);", r"emit(queue.getBuffer(\1), \2);", c)
    c = re.sub(r"queue\.getBatchingQueue\(\d\)\.submitCustom\(matrices, ([^;]*?), \(e, vc\) -> \{(.*?)\n        \}\);", r"{ VertexConsumer vc = queue.getBuffer(\1); MatrixStack.Entry e = matrices.peek();\2\n        }", c, flags=re.S)
    assert "submitCustom" not in c, "Zeichenauftrag nicht umgewandelt"
    s[PK + CR] = c
    for f in (CR, M + "ElytraFeatureRendererMixin.java"):
        s[PK + f] = s[PK + f].replace("net.minecraft.client.render.command.OrderedRenderCommandQueue", "net.minecraft.client.render.VertexConsumerProvider").replace("net/minecraft/client/render/command/OrderedRenderCommandQueue", "net/minecraft/client/render/VertexConsumerProvider").replace("OrderedRenderCommandQueue", "VertexConsumerProvider")
    s.sub(CR, ("PlayerSkinType.SLIM", "net.minecraft.client.util.SkinTextures.Model.SLIM"), ("state.skinTextures.body().texturePath()", "state.skinTextures.texture()"), ("import net.minecraft.entity.player.PlayerSkinType;\n", ""))
    s.sub("CapeManager.java", (".getColor(", ".getColorArgb("), (".setColor(", ".setColorArgb("))
    c = s[PK + CR]; a = c.index("    private static MatrixStack at("); s[PK + CR] = (c[:a] + c[c.index("\n", a) + 1:]).replace("at(e)", "matrices")
    for f, a, b in (("Loot", "net/minecraft/entity/ItemEntity", "ItemEntityRenderState"), ("Crystal", "net/minecraft/entity/decoration/EndCrystalEntity", "EndCrystalEntityRenderState")):
        s.sub(M + f"Styles{f}Mixin.java", ("L" + a + ";FFL", "Lnet/minecraft/client/render/entity/state/" + b + ";L"))
    s.sub(M + "StylesOverlayMixin.java", ("intValue = -1308622593", "intValue = -1291911168"))
    if n < (1, 21, 5):
        s.sub(CR, (".applyTransform(matrices)", ".rotate(matrices)"))
        s.sub(CR, ("limbSwingAmplitude", "limbAmplitudeMultiplier"), ("() -> \"qeekers_white\", ", ""))
        s.sub(M + "BipedModelEmoteMixin.java", ("part.origin", "part.pivot"))
        s.sub("sky/Skies.java", ("RenderSystem.setShader(GameRenderer::getPositionTexProgram)", "RenderSystem.setShader(net.minecraft.client.gl.ShaderProgramKeys.POSITION_TEX)"))
        s.sub(M + "SkyRenderingMixin.java", ("Skies.draw(s)", "Skies.draw(s, new net.minecraft.client.util.math.MatrixStack())"), ("renderTopSky", "renderSky"))
        aw = None
    else:
        s.sub("CapeManager.java", ("new NativeImageBackedTexture(", "new NativeImageBackedTexture(() -> \"qeekers\", "))
        s[PK + "sky/Skies.java"] = neu[PK + "sky/Skies.java"]
        if n < (1, 21, 6): s.sub("sky/Skies.java", ("sky.texture(), false)", "sky.texture(), net.minecraft.util.TriState.FALSE, false)"))
    if n < (1, 21, 6):
        s[PK + M + "FogRendererMixin.java"] = s[PK + M + "FogRendererMixin.java"].replace("net.minecraft.client.render.fog.FogRenderer", "net.minecraft.client.render.BackgroundRenderer").replace("FogRenderer.class", "BackgroundRenderer.class").replace("private void", "private static void").replace("float darkness, boolean thick,", "float darkness,")
    for k in s:
        t = re.sub(r"\.drawTexture\(([^;]*)\);", lambda m: gui_bild(m, "net.minecraft.client.gl.RenderPipelines.GUI_TEXTURED" if n >= (1, 21, 6) else "net.minecraft.client.render.RenderLayer::getGuiTextured"), s[k])
        if n >= (1, 21, 6):
            for a, b in (("getMatrices().push()", "getMatrices().pushMatrix()"), ("getMatrices().pop()", "getMatrices().popMatrix()"), ("getMatrices().translate(width / 2f, logoY + 46, 0)", "getMatrices().translate(width / 2f, logoY + 46)"), ("getMatrices().translate(ix, iy, 0)", "getMatrices().translate(ix, iy)"), ("getMatrices().scale(2f, 2f, 1f)", "getMatrices().scale(2f, 2f)"), ("4, 4, 0xFFFFFF)", "4, 4, 0xFFFFFFFF)")): t = t.replace(a, b)
        s[k] = t
    return s, mix, aw


def gui_bild(m, pipe):
    a, d, cur = [], 0, ""
    for ch in m.group(1):
        if ch == "," and d == 0: a.append(cur.strip()); cur = ""; continue
        d += (ch == "(") - (ch == ")"); cur += ch
    a.append(cur.strip()); assert len(a) == 11, a
    i, x, y, w, h, u, v, rw, rh, tw, th = a
    return f".drawTexture({pipe}, {i}, {x}, {y}, {u}, {v}, {w}, {h}, {rw}, {rh}, {tw}, {th});"


NEUTRAL = ("QeekersConfig.java", "cosmetics/CosmeticModel.java", "cosmetics/CosmeticDefs.java", "emotes/EmoteDefs.java", "styles/StyleDefs.java", "styles/Themes.java")   # ohne Minecraft-Code, für alle gleich


def mojang(v):
    """26.x: eigene Quellen in mod-26/ (offizielle Namen), Abweichungen je Version in ab-26.x/ und hier."""
    n = num(v); M26 = os.path.join(ROOT, "mod-26"); s = load(os.path.join(M26, "src/main/java"))
    for f in NEUTRAL: s[PK + f] = rd(os.path.join(ROOT, "mod/src/main/java", PK + f))
    for k in (2, 3, 4):
        if n >= (26, k): s.update(load(os.path.join(M26, f"ab-26.{k}")))
    if n >= (26, 2): s.sub("mixin/StylesHandMixin.java", ("renderArmWithItem", "submitArmWithItem"))
    if n >= (26, 3):
        s.sub("mixin/StylesHandMixin.java", ("ItemInHandRenderer", "FirstPersonHandsAndItemsRenderer"))
        s.sub("mixin/StylesPopMixin.java", ("net.minecraft.client.renderer.GameRenderer", "net.minecraft.client.player.LocalPlayer"), ("GameRenderer.class", "LocalPlayer.class"))
    if n >= (26, 2): s.sub("sky/Skies.java", ("VertexFormat.Mode.QUADS", ("com.mojang.renderpearl.api.pipeline" if n >= (26, 3) else "com.mojang.blaze3d") + ".PrimitiveTopology.QUADS"))
    if n >= (26, 3):
        s.sub("sky/Skies.java", ("com.mojang.blaze3d.buffers.GpuBuffer", "com.mojang.renderpearl.api.buffers.GpuBuffer"))
        s.sub("cosmetics/CosmeticsFeatureRenderer.java", ("        @Override public VertexConsumer setNormal(", "        @Override public VertexConsumer setUv3(float u, float v) { d.setUv3(u, v); return this; }\n        @Override public VertexConsumer setNormal("))
        s.sub("mixin/PlayerEntityRendererMixin.java", ("matrices.mulPose(q)", "matrices.rotate(q)"))
    if n >= (26, 4):
        s.sub("ui/QeekersMenuScreen.java", ("InventoryScreen.extractEntityInInventoryFollowsMouse(", "net.minecraft.client.gui.screens.social.EntityPortraitWidget.extractEntityInInventoryFollowsMouse("), ("0.0625f, mx, my, minecraft.player)", "0.0625f, minecraft.player)"))
        s.everywhere("net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED", "net.minecraft.client.gui.GuiPipeline.TEXTURED")
        s.everywhere("extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {", "extractRenderState(GuiGraphicsExtractor ctx) {\n        int mouseX = ctx.mouseX(), mouseY = ctx.mouseY();")
        s.everywhere("extractBackground(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta)", "extractBackground(GuiGraphicsExtractor ctx)")
        s.sub("styles/Sorter.java", (" || f instanceof RecipeBookComponent<?> r && r.isVisible()", ""), ("import net.minecraft.client.gui.screens.recipebook.RecipeBookComponent;\n", ""))
        s.sub("mixin/TitleScreenMixin.java", ("int mouseX, int mouseY, float delta, ", "")); s.sub("mixin/InGameHudMixin.java", ("net.minecraft.client.DeltaTracker tick, ", ""))
    mix = json.loads(rd(os.path.join(ROOT, "mod-1.21.11/src/main/resources/qeekers.mixins.json"))); mix["client"].remove("AbstractTextureAccessor")
    return s, mix, None


def sources(v):
    if ALLE[v][0] == "moj": return mojang(v)
    if ALLE[v][0] == "zwischen": return zwischen(v)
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
    res = os.path.join(d, "src/main/resources"); java = 17 if num(v) < (1, 20, 5) else 21 if num(v) < (26,) else 25; moj = art == 'moj'
    mix["compatibilityLevel"] = f"JAVA_{java}"; wr(os.path.join(res, "qeekers.mixins.json"), json.dumps(mix, indent=2))
    f = json.loads(rd(os.path.join(ROOT, "mod/src/main/resources/fabric.mod.json"))); f["depends"] = {"fabricloader": ">=0.15.0", "minecraft": v, "java": f">={java}"}
    if aw: f["accessWidener"] = "qeekers.accesswidener"; wr(os.path.join(res, "qeekers.accesswidener"), aw)
    wr(os.path.join(res, "fabric.mod.json"), json.dumps(f, indent=2, ensure_ascii=False))
    api = fabric_api(v); uses = "PayloadTypeRegistry" in s.get(PK + "emotes/EmoteNet.java", "")
    if uses and not api: raise SystemExit(f"{v}: Fabric API nicht gefunden")
    wr(os.path.join(d, "settings.gradle"), rd(os.path.join(ROOT, "mod-1.21.11/settings.gradle")))
    wr(os.path.join(d, "gradle.properties"), "org.gradle.jvmargs=-Xmx3G\n")
    wr(os.path.join(d, "build.gradle"), f"""plugins {{ id '{'net.fabricmc.fabric-loom' if moj else 'fabric-loom'}' version '{'1.19.7' if moj else '1.14.10'}' }}
version = '{MOD_VERSION}+mc{v}'
group = 'net.qeekers'
base {{ archivesName = 'qeekers-client' }}
def spiegel = repositories.maven {{ name = 'Spiegel'; url = 'https://maven-central.storage-download.googleapis.com/maven2/' }} // zuerst die Kopie von Maven Central fragen, das Original bremst Bau-Server oft aus
repositories.remove(spiegel); repositories.addFirst(spiegel)
{"loom { accessWidenerPath = file('src/main/resources/qeekers.accesswidener') }" if aw else ""}
dependencies {{
    minecraft 'com.mojang:minecraft:{v}'
    {"implementation 'net.fabricmc:fabric-loader:0.20.1'" if moj else f"mappings 'net.fabricmc:yarn:{yarn(v, build)}:v2'\n    modImplementation 'net.fabricmc:fabric-loader:0.18.4'"}
    {("compileOnly" if moj else "modCompileOnly") + " 'net.fabricmc.fabric-api:fabric-api:" + api + "'" if uses else ""}
    {"if (project.hasProperty('mitApi')) " + ("runtimeOnly" if moj else "modLocalRuntime") + " 'net.fabricmc.fabric-api:fabric-api:" + api + "'" if api else ""}
}}
processResources {{
    inputs.property 'version', project.version
    from('../../mod/src/main/resources') {{ exclude 'fabric.mod.json', 'qeekers.mixins.json' }}
    from('../../launcher/resources/cosmetics.json') {{ into 'assets/qeekers' }}
    from('../../launcher/resources/emotes.json') {{ into 'assets/qeekers' }}
    from('../../launcher/resources/cosmetics/tex') {{ into 'assets/qeekers/textures/cosmetics' }}
    filesMatching('fabric.mod.json') {{ expand 'version': project.version }}
}}
tasks.withType(JavaCompile).configureEach {{ it.options.release = {java}; it.options.compilerArgs << '-Xmaxerrs' << '100' }}
""")
    print(v, art, len(s), "Dateien", "Fabric API", api)


if __name__ == "__main__":
    for v in sys.argv[1:] or ALLE: make(v)
