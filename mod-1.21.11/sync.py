"""Übernimmt die gemeinsamen Quellen aus ../mod nach gen/ und passt sie an Minecraft 1.21.11 an.
Dateien, die in src/ liegen, ersetzen das Original komplett."""
import os, re, shutil
H = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(H, "..", "mod", "src", "main", "java"); S = os.path.join(H, "src", "main", "java"); G = os.path.join(H, "gen")
SKIP = {"CustomPayloadReadMixin.java", "WorldRendererSkyMixin.java", "BackgroundRendererMixin.java", "CapeFeatureRendererMixin.java", "PlayerEntityModelEmoteMixin.java"}
R = [
    ("new Identifier(", "Identifier.of("),
    ("import net.minecraft.client.util.SkinTextures;", "import net.minecraft.entity.player.SkinTextures;"),
    ("PositionedSoundInstance.master(", "PositionedSoundInstance.ui("),
    ("InputUtil.isKeyPressed(mc.getWindow().getHandle(),", "InputUtil.isKeyPressed(mc.getWindow(),"),
    ("InputUtil.isKeyPressed(client.getWindow().getHandle(),", "InputUtil.isKeyPressed(client.getWindow(),"),
    ("mouseClicked(double mouseX, double mouseY, int button) {", "mouseClicked(net.minecraft.client.gui.Click click, boolean doubled) {"),
    ("mouseClicked(double x, double y, int button) {", "mouseClicked(net.minecraft.client.gui.Click click, boolean doubled) {\n        double x = click.x(), y = click.y(); int button = click.button();"),
    ("mouseClicked(double mx, double my, int button) {", "mouseClicked(net.minecraft.client.gui.Click click, boolean doubled) {\n        double mx = click.x(), my = click.y(); int button = click.button();"),
    ("keyPressed(int key, int scan, int mods) {", "keyPressed(net.minecraft.client.input.KeyInput input) {\n        int key = input.key();"),
    ("super.keyPressed(key, scan, mods)", "super.keyPressed(input)"),
    (".drawBorder(", ".drawStrokedRectangle("),
    ("getMatrices().push()", "getMatrices().pushMatrix()"), ("getMatrices().pop()", "getMatrices().popMatrix()"),
    ("getMatrices().translate(width / 2f, logoY + 46, 0)", "getMatrices().translate(width / 2f, logoY + 46)"), ("getMatrices().scale(2f, 2f, 1f)", "getMatrices().scale(2f, 2f)"),
    ("ServerAddress.parse(SERVER), info, false)", "ServerAddress.parse(SERVER), info, false, null)"),
    ("render(DrawContext ctx, float tickDelta, CallbackInfo ci)", "render(DrawContext ctx, net.minecraft.client.render.RenderTickCounter tick, CallbackInfo ci)"),
    ("qeekers$hud(DrawContext ctx, float tickDelta, CallbackInfo ci)", "qeekers$hud(DrawContext ctx, net.minecraft.client.render.RenderTickCounter tick, CallbackInfo ci)"),
    ("4, 4, 0xFFFFFF)", "4, 4, 0xFFFFFFFF)"),
    # Styles-Menü
    ("getMatrices().translate(ix, iy, 0)", "getMatrices().translate(ix, iy)"), ("intValue = -1308622593", "intValue = -1291911168"),
    *[("L" + a + ";FFLnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/VertexConsumerProvider;I)V", "Lnet/minecraft/client/render/entity/state/" + b + ";Lnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/command/OrderedRenderCommandQueue;Lnet/minecraft/client/render/state/CameraRenderState;)V")
      for a, b in (("net/minecraft/entity/ItemEntity", "ItemEntityRenderState"), ("net/minecraft/entity/decoration/EndCrystalEntity", "EndCrystalEntityRenderState"))],
    ("frame.setColor(x, y, img.getColor(", "frame.setColorArgb(x, y, img.getColorArgb("), ("out.setColor(x, y, src.getColor(", "out.setColorArgb(x, y, src.getColorArgb("),
    ("new NativeImageBackedTexture(", "new NativeImageBackedTexture(() -> \"qeekers\", "),
    ("tex.setFilter(true, false);", "((net.qeekers.client.mixin.AbstractTextureAccessor) tex).qeekers$sampler(com.mojang.blaze3d.systems.RenderSystem.getSamplerCache().get(com.mojang.blaze3d.textures.FilterMode.LINEAR));"),
]
# drawTexture(id, x, y, b, h, u, v, rb, rh, tb, th) -> drawTexture(PIPELINE, id, x, y, u, v, b, h, rb, rh, tb, th)
DT = re.compile(r"\.drawTexture\(([^;]*)\);")
def dt(m):
    a, d, cur = [], 0, ""
    for ch in m.group(1):
        if ch == "," and d == 0: a.append(cur.strip()); cur = ""; continue
        d += ch in "("; d -= ch in ")"; cur += ch
    a.append(cur.strip()); assert len(a) == 11, a
    i, x, y, w, h, u, v, rw, rh, tw, th = a
    return f".drawTexture(net.minecraft.client.gl.RenderPipelines.GUI_TEXTURED, {i}, {x}, {y}, {u}, {v}, {w}, {h}, {rw}, {rh}, {tw}, {th});"
shutil.rmtree(G, ignore_errors=True)
for root, _, files in os.walk(B):
    for f in files:
        rel = os.path.relpath(os.path.join(root, f), B)
        if f in SKIP or os.path.exists(os.path.join(S, rel)): continue
        t = open(os.path.join(root, f), encoding="utf-8").read()
        for a, b in R: t = t.replace(a, b)
        t = DT.sub(dt, t)
        os.makedirs(os.path.dirname(os.path.join(G, rel)), exist_ok=True); open(os.path.join(G, rel), "w", encoding="utf-8").write(t)
print("Quellen angepasst")
