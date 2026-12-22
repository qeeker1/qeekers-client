package net.qeekers.client.cosmetics;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.player.PlayerSkinType;
import net.minecraft.util.Identifier;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.util.List;

/**
 * Zeichnet Qeekers-Cosmetics (Kronen, Flügel, Begleiter …) und erzeugt Aura-Partikel.
 * Koordinaten wie im Launcher: Ursprung am Hals, y nach oben, z nach vorne.
 */
public class CosmeticsFeatureRenderer extends FeatureRenderer<PlayerEntityRenderState, PlayerEntityModel> {
    private static final Identifier WHITE = Identifier.of("qeekers", "white");
    private static boolean whiteReady = false;

    public CosmeticsFeatureRenderer(FeatureRendererContext<PlayerEntityRenderState, PlayerEntityModel> context) {
        super(context);
    }

    private static void ensureWhite() {
        if (whiteReady) return;
        NativeImage img = new NativeImage(16, 16, false);
        img.fillRect(0, 0, 16, 16, 0xFFFFFFFF);
        MinecraftClient.getInstance().getTextureManager().registerTexture(WHITE, new NativeImageBackedTexture(() -> "qeekers_white", img));
        whiteReady = true;
    }

    /** Spieler zu einem Render-Zustand (Minecraft trennt beides seit 1.21.2). */
    public static AbstractClientPlayerEntity player(PlayerEntityRenderState state) {
        MinecraftClient mc = MinecraftClient.getInstance();
        return mc.world != null && mc.world.getEntityById(state.id) instanceof AbstractClientPlayerEntity p ? p : null;
    }

    /** Laufende Emote-Pose eines Spielers, sonst null. */
    public static float[][] emote(PlayerEntityRenderState state) {
        AbstractClientPlayerEntity p = player(state);
        net.qeekers.client.emotes.EmoteManager.Active a = p == null ? null : net.qeekers.client.emotes.EmoteManager.get(p.getUuid());
        return a == null ? null : a.pose(state.age);
    }

    private static MatrixStack at(MatrixStack.Entry e) { MatrixStack m = new MatrixStack(); m.peek().copy(e); return m; }

    @Override
    public void render(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, PlayerEntityRenderState state, float limbAngle, float limbDistance) {
        if (state.invisible) return;
        AbstractClientPlayerEntity player = player(state);
        if (player == null) return;
        List<String> ids = CosmeticsManager.visible(player.getUuid());
        if (ids.isEmpty()) return;
        double far = state.squaredDistanceToCamera;
        boolean fast = net.qeekers.client.QeekersConfig.get().fast;
        if (far > (fast ? 32 * 32 : 64 * 64)) return;                       // zu weit weg, sieht man nicht
        boolean glow = far < (fast ? 12 * 12 : 40 * 40);
        ensureWhite();

        double t = state.age / 20.0; // Sekunden
        CosmeticModel.Motion motion = CosmeticModel.Motion.of(player.getUuid(), t, state.limbSwingAmplitude * 1.4f);
        boolean slim = state.skinTextures.model() == PlayerSkinType.SLIM;
        Matrix4f[] bones = new Matrix4f[7];
        for (String id : ids) {
            CosmeticDefs.Def def = CosmeticDefs.get(id);
            if (def == null || def.particle() != null) continue;
            if (def.overlay() != null) { overlay(matrices, queue, light, state, def.overlay(), (float) (t % 10000), glow); continue; }
            CosmeticModel m = CosmeticModel.of(def);
            Matrix4f[] pose = m.pose(b -> bones[b] != null ? bones[b] : (bones[b] = bone(matrices, b, slim)), CosmeticsManager.adjust(player.getUuid(), id), t, motion);
            float[] pulse = m.pulse(t);
            // Flügel zeigen nach hinten und wären dadurch grau schattiert: Licht etwas von oben nehmen, dann bleiben die Farben klar
            Vector3f up = "wings".equals(def.slot()) ? bone(matrices, CosmeticModel.BODY, slim).transformDirection(0, 1, 0, new Vector3f()).normalize(0.8f) : null;
            // Gezeichnet wird erst später gesammelt: ein Auftrag je Textur, die Matrizen der Gruppen sind schon fertig
            if (m.hasColor) queue.submitCustom(matrices, def.cutout() ? RenderLayers.entityCutoutNoCull(tex(def, "")) : RenderLayers.entityTranslucent(tex(def, "")), (e, vc) -> emit(vc, m.color, pose, light, pulse, false, up));
            if (m.hasGlow && glow) queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.eyes(tex(def, "_e")), (e, vc) -> emit(vc, m.glow, pose, light, pulse, true, null));
            if (m.hasSolid) queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(WHITE), (e, vc) -> emit(vc, m.solid, pose, light, pulse, false, null));
            if (m.hasClear) queue.submitCustom(matrices, RenderLayers.entityTranslucent(WHITE), (e, vc) -> emit(vc, m.clear, pose, light, pulse, false, null));
        }
    }

    private static final java.util.Map<String, Identifier> TEX = new java.util.HashMap<>();
    private static Identifier tex(CosmeticDefs.Def def, String end) { return TEX.computeIfAbsent(def.tex() + end, k -> Identifier.of("qeekers", "textures/cosmetics/" + k + ".png")); }

    /** Overlay: Spielermodell noch einmal mit dem eigenen Skin, Farbe je Ecke aus einem wandernden Verlauf. */
    private void overlay(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, PlayerEntityRenderState state, CosmeticDefs.Overlay ov, float t, boolean glow) {
        Identifier skin = state.skinTextures.body().texturePath();
        PlayerEntityModel model = getContextModel();
        int alpha = Math.round(ov.strength() * 255) << 24 | 0xFFFFFF;
        queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.entityTranslucent(skin), (e, vc) -> {
            model.setAngles(state); puff(model, 1.012f);
            model.render(at(e), new GradientConsumer(vc, ov, new Matrix4f(e.getPositionMatrix()).invert(), t, false), light, OverlayTexture.DEFAULT_UV, alpha); puff(model, 1f);
        });
        if (glow) queue.getBatchingQueue(2).submitCustom(matrices, RenderLayers.eyes(skin), (e, vc) -> {
            model.setAngles(state); puff(model, 1.012f);
            model.render(at(e), new GradientConsumer(vc, ov, new Matrix4f(e.getPositionMatrix()).invert(), t, true), LightmapTextureManager.MAX_LIGHT_COORDINATE, OverlayTexture.DEFAULT_UV, 0xFFFFFFFF); puff(model, 1f);
        });
    }

    /** Overlay minimal größer als der Spieler, sonst flimmern beide Flächen ineinander (vor allem mit Shadern). */
    private static void puff(PlayerEntityModel m, float k) {
        for (net.minecraft.client.model.ModelPart p : new net.minecraft.client.model.ModelPart[]{m.head, m.body, m.leftArm, m.rightArm, m.leftLeg, m.rightLeg}) { p.xScale = k; p.yScale = k; p.zScale = k; }
    }

    /** Färbt jede Ecke nach ihrer Höhe am Körper – ergibt einen weichen, wandernden Verlauf. */
    private static final class GradientConsumer implements VertexConsumer {
        private final VertexConsumer d;
        private final CosmeticDefs.Overlay ov;
        private final Matrix4f inv;
        private final float t;
        private final boolean glow;
        private final org.joml.Vector3f tmp = new org.joml.Vector3f();
        private final float[] out = new float[4];
        private float px, py, pz;

        GradientConsumer(VertexConsumer d, CosmeticDefs.Overlay ov, Matrix4f inv, float t, boolean glow) {
            this.d = d; this.ov = ov; this.inv = inv; this.t = t; this.glow = glow;
        }

        /** Farbe an einer Stelle (Modell-Raum in Blöcken: y -0.5 = Kopf oben, 1.5 = Füße). */
        private float[] col(float x, float y, float z, float alpha) {
            inv.transformPosition(x, y, z, tmp);
            float n = (tmp.y * 16f + 8f) / 32f;
            float g = n * 0.8f - tmp.x * 16f * 0.012f - t * ov.speed();
            int cn = ov.cols().length;
            float xx = (float) ((g - Math.floor(g)) * cn);
            int i = (int) Math.floor(xx) % cn;
            float f = xx - (float) Math.floor(xx);
            f = f * f * (3 - 2 * f);
            float[] a = ov.cols()[i], b = ov.cols()[(i + 1) % cn];
            float s = 0f;
            if (ov.shine()) {
                double q = n * 1.3 - tmp.x * 16f * 0.03 - t * 0.32;
                s = (float) Math.pow(Math.max(0, 1 - Math.abs((q - Math.floor(q)) - 0.5) * 7), 2);
            }
            float k = glow ? 0.42f : 1f, sk = glow ? 0.5f : 0.6f;
            out[0] = Math.min(1, (a[0] + (b[0] - a[0]) * f) * k + s * sk);
            out[1] = Math.min(1, (a[1] + (b[1] - a[1]) * f) * k + s * sk);
            out[2] = Math.min(1, (a[2] + (b[2] - a[2]) * f) * k + s * sk);
            out[3] = alpha;
            return out;
        }

        @Override public VertexConsumer vertex(float x, float y, float z) { px = x; py = y; pz = z; d.vertex(x, y, z); return this; }
        @Override public VertexConsumer color(int r, int g, int b, int a) {
            float[] c = col(px, py, pz, a / 255f);
            if (glow) { // die Leucht-Ebene mischt seit 1.21 mit Deckkraft statt zu addieren
                float m = Math.max(0.02f, Math.max(c[0], Math.max(c[1], c[2])));
                d.color((int) (c[0] / m * 255), (int) (c[1] / m * 255), (int) (c[2] / m * 255), (int) (m * 0.8f * 255));
                return this;
            }
            d.color((int) (c[0] * 255), (int) (c[1] * 255), (int) (c[2] * 255), a);
            return this;
        }
        @Override public VertexConsumer color(int argb) { return color(argb >> 16 & 255, argb >> 8 & 255, argb & 255, argb >>> 24); }
        @Override public VertexConsumer texture(float u, float v) { d.texture(u, v); return this; }
        @Override public VertexConsumer overlay(int u, int v) { d.overlay(u, v); return this; }
        @Override public VertexConsumer light(int u, int v) { d.light(u, v); return this; }
        @Override public VertexConsumer normal(float x, float y, float z) { d.normal(x, y, z); return this; }
        @Override public VertexConsumer lineWidth(float w) { d.lineWidth(w); return this; }
    }

    /** Bewegt die Matrix an den Knochen; Arme/Beine: Ursprung oben in der Mitte des Körperteils. */
    private void attach(MatrixStack matrices, int bone, boolean slim) {
        PlayerEntityModel m = getContextModel();
        float arm = slim ? 0.5f : 1f;
        switch (bone) {
            case CosmeticModel.HEAD -> m.head.applyTransform(matrices);
            case CosmeticModel.ARM_L -> { m.leftArm.applyTransform(matrices); matrices.translate(arm / 16f, -2 / 16f, 0); }
            case CosmeticModel.ARM_R -> { m.rightArm.applyTransform(matrices); matrices.translate(-arm / 16f, -2 / 16f, 0); }
            case CosmeticModel.LEG_L -> m.leftLeg.applyTransform(matrices);
            case CosmeticModel.LEG_R -> m.rightLeg.applyTransform(matrices);
            case CosmeticModel.FREE -> { }
            default -> m.body.applyTransform(matrices);
        }
    }

    /** Alle Flächen einer Liste von Gruppen zeichnen. Rechnet die Ecken selbst aus, ohne Zwischenobjekte. */
    private static void emit(VertexConsumer vc, float[][] meshes, Matrix4f[] pose, int light, float[] pulse, boolean glow, Vector3f up) {
        for (int i = 0; i < meshes.length; i++) {
            float[] q = meshes[i];
            if (q == null) continue;
            Matrix4f m = pose[i];
            float a = m.m00(), b = m.m10(), c = m.m20(), d = m.m30(), e = m.m01(), f = m.m11(), g = m.m21(), h = m.m31(), j = m.m02(), k = m.m12(), l = m.m22(), n = m.m32();
            float inv = 1f / (float) Math.sqrt(a * a + e * e + j * j), pk = pulse[i];
            for (int p = 0; p < q.length; p += CosmeticModel.Q) {
                float x = q[p + 20] * inv, y = q[p + 21] * inv, z = q[p + 22] * inv;
                float nx = a * x + b * y + c * z, ny = e * x + f * y + g * z, nz = j * x + k * y + l * z;
                if (up != null) { nx += up.x; ny += up.y; nz += up.z; float len = 1f / Math.max(0.01f, (float) Math.sqrt(nx * nx + ny * ny + nz * nz)); nx *= len; ny *= len; nz *= len; }
                boolean lit = q[p + 27] != 0;
                // Leucht-Ebene (glow): volle Helligkeit, pulsiert über die Deckkraft
                float s = lit && !glow ? pk : 1f, ca = glow ? 0.35f + 0.65f * pk : q[p + 26];
                int argb = (int) (ca * 255) << 24 | (int) (q[p + 23] * s * 255) << 16 | (int) (q[p + 24] * s * 255) << 8 | (int) (q[p + 25] * s * 255);
                int li = lit ? LightmapTextureManager.MAX_LIGHT_COORDINATE : light;
                for (int o = p; o < p + 20; o += 5) {
                    float vx = q[o], vy = q[o + 1], vz = q[o + 2];
                    vc.vertex(a * vx + b * vy + c * vz + d, e * vx + f * vy + g * vz + h, j * vx + k * vy + l * vz + n, argb, q[o + 3], q[o + 4], OverlayTexture.DEFAULT_UV, li, nx, ny, nz);
                }
            }
        }
    }

    /** Matrix eines Knochens, umgerechnet in den Launcher-Raum (Pixel, y hoch, z vorne). */
    private Matrix4f bone(MatrixStack matrices, int bone, boolean slim) {
        matrices.push();
        attach(matrices, bone, slim);
        Matrix4f m = new Matrix4f(matrices.peek().getPositionMatrix()).scale(1 / 16f).rotateX((float) Math.PI);
        matrices.pop();
        return m;
    }
}
