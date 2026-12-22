package net.qeekers.client.cosmetics;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.VertexConsumerProvider;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.util.SkinTextures;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.random.Random;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Zeichnet Qeekers-Cosmetics (Kronen, Flügel, Begleiter …) und erzeugt Aura-Partikel.
 * Koordinaten wie im Launcher: Ursprung am Hals, y nach oben, z nach vorne.
 */
public class CosmeticsFeatureRenderer extends FeatureRenderer<AbstractClientPlayerEntity, PlayerEntityModel<AbstractClientPlayerEntity>> {
    private static final Identifier WHITE = new Identifier("qeekers", "white");
    private static boolean whiteReady = false;
    private static final Map<Integer, Long> LAST_PARTICLE = new HashMap<>();

    public CosmeticsFeatureRenderer(FeatureRendererContext<AbstractClientPlayerEntity, PlayerEntityModel<AbstractClientPlayerEntity>> context) {
        super(context);
    }

    private static void ensureWhite() {
        if (whiteReady) return;
        NativeImage img = new NativeImage(16, 16, false);
        img.fillRect(0, 0, 16, 16, 0xFFFFFFFF);
        MinecraftClient.getInstance().getTextureManager().registerTexture(WHITE, new NativeImageBackedTexture(img));
        whiteReady = true;
    }

    @Override
    public void render(MatrixStack matrices, VertexConsumerProvider vertexConsumers, int light, AbstractClientPlayerEntity player,
                       float limbAngle, float limbDistance, float tickDelta, float animationProgress, float headYaw, float headPitch) {
        if (player.isInvisible()) return;
        motion = Math.min(1f, limbDistance * 1.4f);
        List<String> ids = CosmeticsManager.visible(player.getUuid());
        if (ids.isEmpty()) return;
        ensureWhite();

        float t = animationProgress / 20f; // Sekunden
        VertexConsumer solid = vertexConsumers.getBuffer(RenderLayer.getEntityCutoutNoCull(WHITE));
        for (String id : ids) {
            CosmeticDefs.Def def = CosmeticDefs.get(id);
            if (def == null) continue;
            if (def.particle() != null) { particles(player, def.particle()); continue; }
            if (def.overlay() != null) { overlay(matrices, vertexConsumers, light, player, def.overlay(), t); continue; }
            float dy = CosmeticsManager.adjust(player.getUuid(), id);

            boolean headSlot = HEAD_SLOTS.contains(def.slot());
            boolean slim = player.getSkinTextures().model() == SkinTextures.Model.SLIM;
            List<CosmeticDefs.Group> groups = def.groups();
            for (int gi = 0; gi < groups.size(); gi++) {
                CosmeticDefs.Group g = groups.get(gi);
                // Gelenk-Gruppen hängen an ihrer Eltern-Gruppe und damit am gleichen Knochen
                CosmeticDefs.Group root = g;
                while (root.parent() >= 0 && root.parent() < groups.size() && groups.get(root.parent()) != root) root = groups.get(root.parent());
                String boneName = root.bone() != null ? root.bone() : (headSlot ? "head" : "body");
                matrices.push();
                if (root.bone() != null || !FREE_SLOTS.contains(def.slot())) attach(matrices, boneName, slim); // Boden, Aura und Begleiter kippen nicht mit dem Körper
                matrices.scale(1 / 16f, 1 / 16f, 1 / 16f);
                matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(180)); // Launcher-Raum (y hoch, z vorne) -> Modell-Raum
                if (dy != 0) matrices.translate(0, dy, 0); // vom Spieler eingestellte Höhe
                applyGroup(matrices, groups, gi, t); // inkl. Eltern-Gelenke (z.B. Handflügel am Oberflügel)
                float glowK = g.pulse() == 0 ? 1f : 0.7f + 0.3f * (float) Math.sin(t * g.pulse() * 2);
                if (def.tex() != null && !g.cubes().isEmpty()) {
                    Identifier tex = new Identifier("qeekers", "textures/cosmetics/" + def.tex() + ".png");
                    VertexConsumer vc = vertexConsumers.getBuffer(RenderLayer.getEntityTranslucent(tex));
                    for (CosmeticDefs.Cube c : g.cubes()) cube(matrices, vc, c, def.texW(), def.texH(), light, 1f);
                    if (def.emissive()) {
                        // Leuchtende Pixel: zweiter Durchgang wie Spinnenaugen (immer hell)
                        Identifier etex = new Identifier("qeekers", "textures/cosmetics/" + def.tex() + "_e.png");
                        VertexConsumer ev = vertexConsumers.getBuffer(RenderLayer.getEyes(etex));
                        for (CosmeticDefs.Cube c : g.cubes()) cube(matrices, ev, c, def.texW(), def.texH(), LightmapTextureManager.MAX_LIGHT_COORDINATE, glowK);
                    }
                    solid = vertexConsumers.getBuffer(RenderLayer.getEntityCutoutNoCull(WHITE));
                }
                for (CosmeticDefs.Part p : g.parts()) {
                    VertexConsumer vc = p.a() < 1f ? vertexConsumers.getBuffer(RenderLayer.getEntityTranslucent(WHITE)) : solid;
                    box(matrices, vc, p, p.glow() ? LightmapTextureManager.MAX_LIGHT_COORDINATE : light, p.glow() ? glowK : 1f);
                    if (p.a() < 1f) solid = vertexConsumers.getBuffer(RenderLayer.getEntityCutoutNoCull(WHITE));
                }
                matrices.pop();
            }
        }
    }

    /**
     * Overlay: das Spielermodell noch einmal mit dem eigenen Skin zeichnen, die Farbe je Ecke aus einem
     * wandernden Verlauf (gleich wie im Launcher). Erst umfärben (durchscheinend), dann etwas Leuchten (additiv).
     */
    private void overlay(MatrixStack matrices, VertexConsumerProvider vcp, int light, AbstractClientPlayerEntity player,
                         CosmeticDefs.Overlay ov, float t) {
        Identifier skin = player.getSkinTextures().texture();
        Matrix4f inv = new Matrix4f(matrices.peek().getPositionMatrix()).invert();
        PlayerEntityModel<AbstractClientPlayerEntity> model = getContextModel();
        model.render(matrices, new GradientConsumer(vcp.getBuffer(RenderLayer.getEntityTranslucent(skin)), ov, inv, t, false),
                light, OverlayTexture.DEFAULT_UV, 1f, 1f, 1f, ov.strength());
        model.render(matrices, new GradientConsumer(vcp.getBuffer(RenderLayer.getEyes(skin)), ov, inv, t, true),
                LightmapTextureManager.MAX_LIGHT_COORDINATE, OverlayTexture.DEFAULT_UV, 1f, 1f, 1f, 1f);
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

        @Override
        public void vertex(float x, float y, float z, float red, float green, float blue, float alpha, float u, float v,
                           int overlay, int light, float nx, float ny, float nz) {
            float[] c = col(x, y, z, alpha);
            d.vertex(x, y, z, c[0], c[1], c[2], c[3], u, v, overlay, light, nx, ny, nz);
        }

        @Override public VertexConsumer vertex(double x, double y, double z) { px = (float) x; py = (float) y; pz = (float) z; d.vertex(x, y, z); return this; }
        @Override public VertexConsumer color(int r, int g, int b, int a) {
            float[] c = col(px, py, pz, a / 255f);
            d.color((int) (c[0] * 255), (int) (c[1] * 255), (int) (c[2] * 255), a);
            return this;
        }
        @Override public VertexConsumer texture(float u, float v) { d.texture(u, v); return this; }
        @Override public VertexConsumer overlay(int u, int v) { d.overlay(u, v); return this; }
        @Override public VertexConsumer light(int u, int v) { d.light(u, v); return this; }
        @Override public VertexConsumer normal(float x, float y, float z) { d.normal(x, y, z); return this; }
        @Override public void next() { d.next(); }
        @Override public void fixedColor(int r, int g, int b, int a) { d.fixedColor(r, g, b, a); }
        @Override public void unfixColor() { d.unfixColor(); }
    }

    private static final java.util.Set<String> FREE_SLOTS = java.util.Set.of("effect", "aura", "buddy");
    private static final java.util.Set<String> HEAD_SLOTS = java.util.Set.of("hat", "bandana", "face", "head");

    /** Bewegt die Matrix an den Knochen; Arme/Beine: Ursprung oben in der Mitte des Körperteils. */
    private void attach(MatrixStack matrices, String bone, boolean slim) {
        PlayerEntityModel<AbstractClientPlayerEntity> m = getContextModel();
        float arm = slim ? 0.5f : 1f;
        switch (bone) {
            case "head" -> m.head.rotate(matrices);
            case "armL" -> { m.leftArm.rotate(matrices); matrices.translate(arm / 16f, -2 / 16f, 0); }
            case "armR" -> { m.rightArm.rotate(matrices); matrices.translate(-arm / 16f, -2 / 16f, 0); }
            case "legL" -> m.leftLeg.rotate(matrices);
            case "legR" -> m.rightLeg.rotate(matrices);
            default -> m.body.rotate(matrices);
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
        matrices.push();
        float cx = c.x() + c.w() / 2, cy = c.y() + c.h() / 2, cz = c.z() + c.d() / 2;
        matrices.translate(cx, cy, cz);
        if (c.rx() != 0) matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees(c.rx()));
        if (c.ry() != 0) matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(c.ry()));
        if (c.rz() != 0) matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(c.rz()));
        Matrix4f m = matrices.peek().getPositionMatrix();
        Matrix3f n = matrices.peek().getNormalMatrix();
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
                vc.vertex(m, x, y, z).color(k, k, k, 1f).texture(tc[oi][0], tc[oi][1])
                  .overlay(OverlayTexture.DEFAULT_UV).light(light).normal(n, f[4][0], f[4][1], f[4][2]).next();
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
        Matrix3f n = matrices.peek().getNormalMatrix();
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

    private static void quad(VertexConsumer vc, Matrix4f m, Matrix3f n, float r, float g, float b, float a, int light,
                             float nx, float ny, float nz, float... v) {
        float[][] uv = {{0, 1}, {1, 1}, {1, 0}, {0, 0}};
        for (int i = 0; i < 4; i++) {
            vc.vertex(m, v[i * 3], v[i * 3 + 1], v[i * 3 + 2]).color(r, g, b, a).texture(uv[i][0], uv[i][1])
              .overlay(OverlayTexture.DEFAULT_UV).light(light).normal(n, nx, ny, nz).next();
        }
    }

    private static void particles(AbstractClientPlayerEntity player, String type) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.world == null || mc.isPaused() || type == null) return;
        long now = System.currentTimeMillis();
        Long last = LAST_PARTICLE.get(player.getId());
        if (last != null && now - last < 110) return; // ca. 9 pro Sekunde
        LAST_PARTICLE.put(player.getId(), now);
        if (LAST_PARTICLE.size() > 512) LAST_PARTICLE.clear();

        Random rnd = player.getRandom();
        double a = rnd.nextDouble() * Math.PI * 2, r = 0.4 + rnd.nextDouble() * 0.4;
        double x = player.getX() + Math.cos(a) * r, z = player.getZ() + Math.sin(a) * r;
        double y = player.getY() + rnd.nextDouble() * 1.9;
        ParticleEffect effect;
        double vx = 0, vy = 0, vz = 0;
        switch (type) {
            case "snow" -> { effect = ParticleTypes.SNOWFLAKE; y = player.getY() + 2.1 + rnd.nextDouble() * 0.4; vy = -0.03; }
            case "flame" -> { effect = ParticleTypes.FLAME; y = player.getY() + rnd.nextDouble() * 0.6; vy = 0.04; }
            case "spark" -> { effect = ParticleTypes.ELECTRIC_SPARK; vx = (rnd.nextDouble() - .5) * .2; vy = (rnd.nextDouble() - .5) * .2; vz = (rnd.nextDouble() - .5) * .2; }
            case "portal" -> { effect = ParticleTypes.PORTAL; vx = -Math.cos(a) * .5; vz = -Math.sin(a) * .5; vy = -0.2; }
            case "cherry" -> { effect = ParticleTypes.CHERRY_LEAVES; y = player.getY() + 2.2; }
            case "sparkle" -> { effect = ParticleTypes.END_ROD; y = player.getY() + rnd.nextDouble() * 0.4; vy = 0.05; }
            case "butterfly" -> { effect = ParticleTypes.SNOWFLAKE; vx = -Math.sin(a) * 0.04; vz = Math.cos(a) * 0.04; vy = 0.01; }
            case "heart" -> { effect = ParticleTypes.HEART; y = player.getY() + 1.9 + rnd.nextDouble() * 0.3; }
            case "note" -> { effect = ParticleTypes.NOTE; y = player.getY() + 2.0 + rnd.nextDouble() * 0.3; vx = rnd.nextDouble(); }
            case "star" -> { effect = ParticleTypes.GLOW; vy = 0.02; }
            default -> { return; }
        }
        mc.world.addParticle(effect, x, y, z, vx, vy, vz);
    }
}
