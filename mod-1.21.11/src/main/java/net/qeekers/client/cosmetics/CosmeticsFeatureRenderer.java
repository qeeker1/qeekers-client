package net.qeekers.client.cosmetics;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.player.PlayerSkinType;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;
import org.joml.Matrix4f;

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
        motion = Math.min(1f, state.limbSwingAmplitude * 1.4f);
        List<String> ids = CosmeticsManager.visible(player.getUuid());
        if (ids.isEmpty()) return;
        ensureWhite();

        float t = state.age / 20f; // Sekunden
        boolean slim = state.skinTextures.model() == PlayerSkinType.SLIM;
        for (String id : ids) {
            CosmeticDefs.Def def = CosmeticDefs.get(id);
            if (def == null || def.particle() != null) continue;
            if (def.overlay() != null) { overlay(matrices, queue, light, state, def.overlay(), t); continue; }
            float dy = CosmeticsManager.adjust(player.getUuid(), id);

            boolean headSlot = HEAD_SLOTS.contains(def.slot());
            List<CosmeticDefs.Group> groups = def.groups();
            for (int gi = 0; gi < groups.size(); gi++) {
                CosmeticDefs.Group g = groups.get(gi);
                if (g.cubes().isEmpty() && g.parts().isEmpty()) continue;
                // Gelenk-Gruppen hängen an ihrer Eltern-Gruppe und damit am gleichen Knochen
                CosmeticDefs.Group root = g;
                while (root.parent() >= 0 && root.parent() < groups.size() && groups.get(root.parent()) != root) root = groups.get(root.parent());
                String boneName = root.bone() != null ? root.bone() : (headSlot ? "head" : "body");
                matrices.push();
                if (root.bone() != null || !FREE_SLOTS.contains(def.slot())) attach(matrices, boneName, slim); // Boden, Aura und Begleiter kippen nicht mit dem Körper
                matrices.scale(1 / 16f, 1 / 16f, 1 / 16f);
                matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(180)); // Launcher-Raum (y hoch, z vorne) -> Modell-Raum
                if (dy != 0) matrices.translate(0, dy, 0); // vom Spieler eingestellte Höhe
                applyGroup(matrices, groups, gi, t);
                float glowK = g.pulse() == 0 ? 1f : 0.7f + 0.3f * (float) Math.sin(t * g.pulse() * 2);
                // Gezeichnet wird erst später gesammelt – die Matrix merkt sich Minecraft pro Auftrag
                if (def.tex() != null && !g.cubes().isEmpty()) {
                    Identifier tex = Identifier.of("qeekers", "textures/cosmetics/" + def.tex() + ".png");
                    queue.submitCustom(matrices, RenderLayers.entityTranslucent(tex), (e, vc) -> {
                        MatrixStack ms = at(e);
                        for (CosmeticDefs.Cube c : g.cubes()) cube(ms, vc, c, def.texW(), def.texH(), light, 1f);
                    });
                    if (def.emissive()) {
                        Identifier etex = Identifier.of("qeekers", "textures/cosmetics/" + def.tex() + "_e.png");
                        queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.eyes(etex), (e, vc) -> {
                            MatrixStack ms = at(e);
                            for (CosmeticDefs.Cube c : g.cubes()) cube(ms, vc, c, def.texW(), def.texH(), LightmapTextureManager.MAX_LIGHT_COORDINATE, -glowK);
                        });
                    }
                }
                for (CosmeticDefs.Part p : g.parts()) {
                    RenderLayer layer = p.a() < 1f ? RenderLayers.entityTranslucent(WHITE) : RenderLayers.entityCutoutNoCull(WHITE);
                    queue.submitCustom(matrices, layer, (e, vc) -> box(at(e), vc, p, p.glow() ? LightmapTextureManager.MAX_LIGHT_COORDINATE : light, p.glow() ? glowK : 1f));
                }
                matrices.pop();
            }
        }
    }

    /** Overlay: Spielermodell noch einmal mit dem eigenen Skin, Farbe je Ecke aus einem wandernden Verlauf. */
    private void overlay(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, PlayerEntityRenderState state, CosmeticDefs.Overlay ov, float t) {
        Identifier skin = state.skinTextures.body().texturePath();
        PlayerEntityModel model = getContextModel();
        int alpha = Math.round(ov.strength() * 255) << 24 | 0xFFFFFF;
        queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.entityTranslucent(skin), (e, vc) -> {
            model.setAngles(state); puff(model, 1.012f);
            model.render(at(e), new GradientConsumer(vc, ov, new Matrix4f(e.getPositionMatrix()).invert(), t, false), light, OverlayTexture.DEFAULT_UV, alpha); puff(model, 1f);
        });
        queue.getBatchingQueue(2).submitCustom(matrices, RenderLayers.eyes(skin), (e, vc) -> {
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
            return new float[]{
                Math.min(1, (a[0] + (b[0] - a[0]) * f) * k + s * sk),
                Math.min(1, (a[1] + (b[1] - a[1]) * f) * k + s * sk),
                Math.min(1, (a[2] + (b[2] - a[2]) * f) * k + s * sk), alpha};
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

    private static final java.util.Set<String> FREE_SLOTS = java.util.Set.of("effect", "aura", "buddy");
    private static final java.util.Set<String> HEAD_SLOTS = java.util.Set.of("hat", "bandana", "face", "head");

    /** Bewegt die Matrix an den Knochen; Arme/Beine: Ursprung oben in der Mitte des Körperteils. */
    private void attach(MatrixStack matrices, String bone, boolean slim) {
        PlayerEntityModel m = getContextModel();
        float arm = slim ? 0.5f : 1f;
        switch (bone) {
            case "head" -> m.head.applyTransform(matrices);
            case "armL" -> { m.leftArm.applyTransform(matrices); matrices.translate(arm / 16f, -2 / 16f, 0); }
            case "armR" -> { m.rightArm.applyTransform(matrices); matrices.translate(-arm / 16f, -2 / 16f, 0); }
            case "legL" -> m.leftLeg.applyTransform(matrices);
            case "legR" -> m.rightLeg.applyTransform(matrices);
            default -> m.body.applyTransform(matrices);
        }
    }

    /** Verschiebt/dreht an den Drehpunkt einer Gruppe – zuerst die Eltern-Gruppe. */
    /** Gleiche Formen wie wave() in viewer.js. */
    private static float wave(int shape, double x) {
        if (shape == 1) {
            double p = ((x / (Math.PI * 2)) % 1 + 1) % 1;
            return (float) (p < 0.35 ? Math.cos(Math.PI * p / 0.35) : -Math.cos(Math.PI * (p - 0.35) / 0.65));
        }
        if (shape == 2) return (float) ((Math.sin(x) + 0.5 * Math.sin(2.3 * x + 1.7) + 0.25 * Math.sin(4.1 * x + 3.1)) / 1.75);
        return (float) Math.sin(x);
    }

    /** 0 = steht, 1 = läuft (aus der Beinbewegung des Spielers). */
    private static float motion = 0f;

    private static void applyGroup(MatrixStack matrices, List<CosmeticDefs.Group> groups, int index, float t) {
        CosmeticDefs.Group g = groups.get(index);
        if (g.parent() >= 0 && g.parent() < index) applyGroup(matrices, groups, g.parent(), t);
        float bob = g.bobAmp() == 0 ? 0 : (float) Math.sin(t * g.bobSpeed() * 2) * g.bobAmp();
        if (g.fallDist() > 0) bob -= Math.signum(g.fallSpeed()) * (float) ((t * Math.abs(g.fallSpeed()) + g.fallPhase() * g.fallDist()) % g.fallDist()); // < 0 = steigt
        matrices.translate(g.px(), g.py() + bob, g.pz());
        float[] rot = {g.rx(), g.ry() + t * g.spin(), g.rz()};
        for (CosmeticDefs.Osc o : g.osc()) {
            float amp = o.amp() * (1 + o.move() * motion), sp = o.speed() * (1 + o.moveSpeed() * motion);
            rot[o.axis()] += wave(o.shape(), t * sp * 2 + o.phase()) * amp;
        }
        for (int k = 0; k < 3; k++) rot[k] += g.moveRot()[k] * motion;
        matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(rot[0]));
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(rot[1]));
        matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(rot[2]));
        if (g.scale() != 1f) matrices.scale(g.scale(), g.scale(), g.scale());
    }

    // Ecken je Seite (von außen gesehen: oben links, oben rechts, unten rechts, unten links) + Normale – wie viewer.js
    private static final float[][][] FACE = {
        {{0, 1, 1}, {1, 1, 1}, {1, 0, 1}, {0, 0, 1}, {0, 0, 1}},     // f
        {{1, 1, 0}, {0, 1, 0}, {0, 0, 0}, {1, 0, 0}, {0, 0, -1}},    // b
        {{1, 1, 1}, {1, 1, 0}, {1, 0, 0}, {1, 0, 1}, {1, 0, 0}},     // l
        {{0, 1, 0}, {0, 1, 1}, {0, 0, 1}, {0, 0, 0}, {-1, 0, 0}},    // r
        {{0, 1, 0}, {1, 1, 0}, {1, 1, 1}, {0, 1, 1}, {0, 1, 0}},     // t
        {{0, 0, 1}, {1, 0, 1}, {1, 0, 0}, {0, 0, 0}, {0, -1, 0}},    // d
    };

    /** Texturierter Würfel (Koordinaten im Launcher-Raum, Drehung um die eigene Mitte). */
    private static void cube(MatrixStack matrices, VertexConsumer vc, CosmeticDefs.Cube c, int tw, int th, int light, float k) {
        // k < 0 = Leucht-Ebene: volle Helligkeit, pulsiert über die Deckkraft
        float b = k < 0 ? 1f : k, a = k < 0 ? 0.35f - 0.65f * k : 1f;
        matrices.push();
        float cx = c.x() + c.w() / 2, cy = c.y() + c.h() / 2, cz = c.z() + c.d() / 2;
        matrices.translate(cx, cy, cz);
        if (c.rx() != 0) matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(c.rx()));
        if (c.ry() != 0) matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(c.ry()));
        if (c.rz() != 0) matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(c.rz()));
        Matrix4f m = matrices.peek().getPositionMatrix();
        MatrixStack.Entry n = matrices.peek();
        float[] size = {c.w(), c.h(), c.d()};
        for (int s = 0; s < 6; s++) {
            float[] uv = c.faces()[s];
            if (uv == null) continue;
            float u0 = uv[0] / tw, u1 = (uv[0] + uv[2]) / tw, v0 = uv[1] / th, v1 = (uv[1] + uv[3]) / th;
            float[][] f = FACE[s];
            float[][] tc = {{u0, v0}, {u1, v0}, {u1, v1}, {u0, v1}};
            // gegen den Uhrzeigersinn wie im Launcher: TL, BL, BR, TR
            int[] order = {0, 3, 2, 1};
            for (int oi : order) {
                float x = (f[oi][0] - 0.5f) * size[0], y = (f[oi][1] - 0.5f) * size[1], z = (f[oi][2] - 0.5f) * size[2];
                vc.vertex(m, x, y, z).color(b, b, b, a).texture(tc[oi][0], tc[oi][1])
                  .overlay(OverlayTexture.DEFAULT_UV).light(light).normal(n, f[4][0], f[4][1], f[4][2]);
            }
        }
        matrices.pop();
    }

    private static void box(MatrixStack matrices, VertexConsumer vc, CosmeticDefs.Part p, int light, float k) {
        matrices.push();
        matrices.translate(p.x() + p.w() / 2, p.y() + p.h() / 2, p.z() + p.d() / 2);
        if (p.rx() != 0) matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(p.rx()));
        if (p.ry() != 0) matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(p.ry()));
        if (p.rz() != 0) matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(p.rz()));
        Matrix4f m = matrices.peek().getPositionMatrix();
        MatrixStack.Entry n = matrices.peek();
        float x0 = -p.w() / 2, x1 = p.w() / 2, y0 = -p.h() / 2, y1 = p.h() / 2, z0 = -p.d() / 2, z1 = p.d() / 2;
        float r = p.r() * k, g = p.g() * k, b = p.b() * k, a = p.a();
        // je Seite 4 Ecken
        quad(vc, m, n, r, g, b, a, light, 0, 0, 1, x0, y0, z1, x1, y0, z1, x1, y1, z1, x0, y1, z1);
        quad(vc, m, n, r, g, b, a, light, 0, 0, -1, x1, y0, z0, x0, y0, z0, x0, y1, z0, x1, y1, z0);
        quad(vc, m, n, r, g, b, a, light, 1, 0, 0, x1, y0, z1, x1, y0, z0, x1, y1, z0, x1, y1, z1);
        quad(vc, m, n, r, g, b, a, light, -1, 0, 0, x0, y0, z0, x0, y0, z1, x0, y1, z1, x0, y1, z0);
        quad(vc, m, n, r, g, b, a, light, 0, 1, 0, x0, y1, z1, x1, y1, z1, x1, y1, z0, x0, y1, z0);
        quad(vc, m, n, r, g, b, a, light, 0, -1, 0, x0, y0, z0, x1, y0, z0, x1, y0, z1, x0, y0, z1);
        matrices.pop();
    }

    private static void quad(VertexConsumer vc, Matrix4f m, MatrixStack.Entry n, float r, float g, float b, float a, int light,
                             float nx, float ny, float nz, float... v) {
        float[][] uv = {{0, 1}, {1, 1}, {1, 0}, {0, 0}};
        for (int i = 0; i < 4; i++) {
            vc.vertex(m, v[i * 3], v[i * 3 + 1], v[i * 3 + 2]).color(r, g, b, a).texture(uv[i][0], uv[i][1])
              .overlay(OverlayTexture.DEFAULT_UV).light(light).normal(n, nx, ny, nz);
        }
    }
}
