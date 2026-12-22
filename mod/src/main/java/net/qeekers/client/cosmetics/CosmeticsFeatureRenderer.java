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
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.util.SkinTextures;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.random.Random;
import org.joml.Matrix4f;
import org.joml.Vector3f;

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
        List<String> ids = CosmeticsManager.visible(player.getUuid());
        if (ids.isEmpty()) return;
        double far = MinecraftClient.getInstance().getEntityRenderDispatcher().getSquaredDistanceToCamera(player);
        boolean fast = net.qeekers.client.QeekersConfig.get().fast;
        if (far > (fast ? 32 * 32 : 64 * 64)) return;                       // zu weit weg, sieht man nicht
        boolean glow = far < (fast ? 12 * 12 : 40 * 40);
        ensureWhite();

        double t = animationProgress / 20.0; // Sekunden
        CosmeticModel.Motion motion = CosmeticModel.Motion.of(player.getUuid(), t, limbDistance * 1.4f);
        boolean slim = player.getSkinTextures().model() == SkinTextures.Model.SLIM;
        Matrix4f[] bones = new Matrix4f[7];
        for (String id : ids) {
            CosmeticDefs.Def def = CosmeticDefs.get(id);
            if (def == null) continue;
            if (def.particle() != null) { if (glow) particles(player, def.particle()); continue; }
            if (def.overlay() != null) { overlay(matrices, vertexConsumers, light, player, def.overlay(), (float) (t % 10000), glow); continue; }
            CosmeticModel m = CosmeticModel.of(def);
            Matrix4f[] pose = m.pose(b -> bones[b] != null ? bones[b] : (bones[b] = bone(matrices, b, slim)), CosmeticsManager.adjust(player.getUuid(), id), t, motion);
            float[] pulse = m.pulse(t);
            // Flügel zeigen nach hinten und wären dadurch grau schattiert: Licht etwas von oben nehmen, dann bleiben die Farben klar
            Vector3f up = "wings".equals(def.slot()) ? bone(matrices, CosmeticModel.BODY, slim).transformDirection(0, 1, 0, new Vector3f()).normalize(0.8f) : null;
            if (m.hasColor) emit(vertexConsumers.getBuffer(def.cutout() ? RenderLayer.getEntityCutoutNoCull(tex(def, "")) : RenderLayer.getEntityTranslucent(tex(def, ""))), m.color, pose, light, pulse, false, up);
            if (m.hasGlow && glow) emit(vertexConsumers.getBuffer(RenderLayer.getEyes(tex(def, "_e"))), m.glow, pose, light, pulse, true, null); // leuchtende Pixel wie Spinnenaugen
            if (m.hasSolid) emit(vertexConsumers.getBuffer(RenderLayer.getEntityCutoutNoCull(WHITE)), m.solid, pose, light, pulse, false, null);
            if (m.hasClear) emit(vertexConsumers.getBuffer(RenderLayer.getEntityTranslucent(WHITE)), m.clear, pose, light, pulse, false, null);
        }
    }

    private static final java.util.Map<String, Identifier> TEX = new java.util.HashMap<>();
    private static Identifier tex(CosmeticDefs.Def def, String end) { return TEX.computeIfAbsent(def.tex() + end, k -> new Identifier("qeekers", "textures/cosmetics/" + k + ".png")); }

    /**
     * Overlay: das Spielermodell noch einmal mit dem eigenen Skin zeichnen, die Farbe je Ecke aus einem
     * wandernden Verlauf (gleich wie im Launcher). Erst umfärben (durchscheinend), dann etwas Leuchten (additiv).
     */
    private void overlay(MatrixStack matrices, VertexConsumerProvider vcp, int light, AbstractClientPlayerEntity player,
                         CosmeticDefs.Overlay ov, float t, boolean glow) {
        Identifier skin = player.getSkinTextures().texture();
        Matrix4f inv = new Matrix4f(matrices.peek().getPositionMatrix()).invert();
        PlayerEntityModel<AbstractClientPlayerEntity> model = getContextModel();
        model.render(matrices, new GradientConsumer(vcp.getBuffer(RenderLayer.getEntityTranslucent(skin)), ov, inv, t, false),
                light, OverlayTexture.DEFAULT_UV, 1f, 1f, 1f, ov.strength());
        if (glow) model.render(matrices, new GradientConsumer(vcp.getBuffer(RenderLayer.getEyes(skin)), ov, inv, t, true),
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

    /** Bewegt die Matrix an den Knochen; Arme/Beine: Ursprung oben in der Mitte des Körperteils. */
    private void attach(MatrixStack matrices, int bone, boolean slim) {
        PlayerEntityModel<AbstractClientPlayerEntity> m = getContextModel();
        float arm = slim ? 0.5f : 1f;
        switch (bone) {
            case CosmeticModel.HEAD -> m.head.rotate(matrices);
            case CosmeticModel.ARM_L -> { m.leftArm.rotate(matrices); matrices.translate(arm / 16f, -2 / 16f, 0); }
            case CosmeticModel.ARM_R -> { m.rightArm.rotate(matrices); matrices.translate(-arm / 16f, -2 / 16f, 0); }
            case CosmeticModel.LEG_L -> m.leftLeg.rotate(matrices);
            case CosmeticModel.LEG_R -> m.rightLeg.rotate(matrices);
            case CosmeticModel.FREE -> { }
            default -> m.body.rotate(matrices);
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
                float s = lit ? pk : 1f, cr = q[p + 23] * s, cg = q[p + 24] * s, cb = q[p + 25] * s, ca = q[p + 26];
                int li = lit ? LightmapTextureManager.MAX_LIGHT_COORDINATE : light;
                for (int o = p; o < p + 20; o += 5) {
                    float vx = q[o], vy = q[o + 1], vz = q[o + 2];
                    vc.vertex(a * vx + b * vy + c * vz + d, e * vx + f * vy + g * vz + h, j * vx + k * vy + l * vz + n, cr, cg, cb, ca, q[o + 3], q[o + 4], OverlayTexture.DEFAULT_UV, li, nx, ny, nz);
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
