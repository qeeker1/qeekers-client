package net.qeekers.client.sky;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.BufferBuilder;
import net.minecraft.client.render.BufferRenderer;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.CameraSubmersionType;
import net.minecraft.client.render.DimensionEffects;
import net.minecraft.client.render.GameRenderer;
import net.minecraft.client.render.Tessellator;
import net.minecraft.client.render.VertexFormat;
import net.minecraft.client.render.VertexFormats;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;
import net.qeekers.client.QeekersClient;
import net.qeekers.client.QeekersConfig;
import org.joml.Matrix4f;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Eigene Himmel: Würfel-Atlas 3x2 aus tools/make_skies.py. Nur Optik, nur in der Oberwelt. */
public final class Skies {
    public record Sky(String id, String name, float r, float g, float b, Identifier texture) {}

    private static final List<Sky> ALL = new ArrayList<>();

    private Skies() {}

    public static List<Sky> all() { return ALL; }

    public static void load() {
        try (InputStream in = Skies.class.getResourceAsStream("/assets/qeekers/skies.json")) {
            if (in == null) return;
            for (JsonElement e : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonArray()) {
                JsonObject o = e.getAsJsonObject();
                int c = Integer.parseInt(o.get("fog").getAsString().substring(1), 16);
                String id = o.get("id").getAsString();
                ALL.add(new Sky(id, o.get("name").getAsString(), ((c >> 16) & 255) / 255f, ((c >> 8) & 255) / 255f, (c & 255) / 255f,
                        new Identifier(QeekersClient.MOD_ID, "textures/sky/" + id + ".png")));
            }
        } catch (Exception ex) { QeekersClient.LOGGER.error("skies.json unlesbar", ex); }
    }

    public static Sky byId(String id) {
        for (Sky s : ALL) if (s.id().equals(id)) return s;
        return null;
    }

    /** Aktiver Himmel oder null. Unter Wasser, bei Blindheit und in Nether/End bleibt alles wie in Minecraft. */
    public static Sky active(Camera camera) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.world == null || QeekersConfig.get().sky.isEmpty()) return null;
        if (mc.world.getDimensionEffects().getSkyType() != DimensionEffects.SkyType.NORMAL) return null;
        if (camera.getSubmersionType() != CameraSubmersionType.NONE) return null;
        if (camera.getFocusedEntity() instanceof LivingEntity l
                && (l.hasStatusEffect(StatusEffects.BLINDNESS) || l.hasStatusEffect(StatusEffects.DARKNESS))) return null;
        return byId(QeekersConfig.get().sky);
    }

    /** Richtung eines Texels; gleiche Reihenfolge wie FACES in tools/make_skies.py. */
    private static float[] dir(int face, float u, float v) {
        return switch (face) {
            case 0 -> new float[]{u, -v, -1};
            case 1 -> new float[]{1, -v, u};
            case 2 -> new float[]{-u, -v, 1};
            case 3 -> new float[]{-1, -v, -u};
            case 4 -> new float[]{u, 1, v};
            default -> new float[]{u, -1, -v};
        };
    }

    public static void draw(Sky sky, MatrixStack matrices) {
        float angle = (System.currentTimeMillis() % 1_800_000L) / 1_800_000f * 360f; // dreht sich in 30 min einmal
        matrices.push();
        matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(angle));
        Matrix4f m = matrices.peek().getPositionMatrix();
        RenderSystem.depthMask(false);
        RenderSystem.disableCull();
        RenderSystem.disableBlend();
        RenderSystem.setShaderColor(1f, 1f, 1f, 1f);
        RenderSystem.setShader(GameRenderer::getPositionTexProgram);
        RenderSystem.setShaderTexture(0, sky.texture());
        BufferBuilder b = Tessellator.getInstance().getBuffer();
        b.begin(VertexFormat.DrawMode.QUADS, VertexFormats.POSITION_TEXTURE);
        float s = 60f, e = 0.25f / 512f; // e: Rand nicht in die Nachbarseite laufen lassen
        int[][] corners = {{-1, -1}, {-1, 1}, {1, 1}, {1, -1}};
        for (int f = 0; f < 6; f++) {
            for (int[] c : corners) {
                float[] d = dir(f, c[0], c[1]);
                float tu = (f % 3 + (c[0] < 0 ? e : 1 - e)) / 3f, tv = (f / 3 + (c[1] < 0 ? e : 1 - e)) / 2f;
                b.vertex(m, d[0] * s, d[1] * s, d[2] * s).texture(tu, tv).next();
            }
        }
        BufferRenderer.drawWithGlobalProgram(b.end());
        RenderSystem.enableCull();
        RenderSystem.depthMask(true);
        matrices.pop();
    }
}
