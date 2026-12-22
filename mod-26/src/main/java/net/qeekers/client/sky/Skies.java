package net.qeekers.client.sky;

import net.qeekers.client.Mc;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.buffers.GpuBuffer;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.Identifier;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.dimension.BuiltinDimensionTypes;
import net.minecraft.world.level.material.FogType;
import net.qeekers.client.QeekersClient;
import net.qeekers.client.QeekersConfig;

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
                        Identifier.fromNamespaceAndPath(QeekersClient.MOD_ID, "textures/sky/" + id + ".png")));
            }
        } catch (Exception ex) { QeekersClient.LOGGER.error("skies.json unlesbar", ex); }
    }

    public static Sky byId(String id) {
        for (Sky s : ALL) if (s.id().equals(id)) return s;
        return null;
    }

    /** Aktiver Himmel oder null. Unter Wasser, bei Blindheit und in Nether/End bleibt alles wie in Minecraft. */
    public static Sky active(Camera camera) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || QeekersConfig.get().sky.isEmpty()) return null;
        if (!mc.level.dimensionTypeRegistration().is(BuiltinDimensionTypes.OVERWORLD)) return null;
        if (Mc.fog(camera) != FogType.NONE) return null;
        if (camera.entity() instanceof LivingEntity l
                && (l.hasEffect(MobEffects.BLINDNESS) || l.hasEffect(MobEffects.DARKNESS))) return null;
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

    private static GpuBuffer box;

    /** Würfel um den Spieler, 6 Flächen, Vorderseite nach innen. Liegt nur einmal im Grafikspeicher. */
    public static GpuBuffer box() {
        if (box != null) return box;
        float s = 60f, e = 0.25f / 512f; // e: Rand nicht in die Nachbarseite laufen lassen
        int[][] corners = {{-1, -1}, {-1, 1}, {1, 1}, {1, -1}};
        try (ByteBufferBuilder mem = new ByteBufferBuilder(4096)) {
            BufferBuilder b = new BufferBuilder(mem, VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_TEX_COLOR);
            for (int f = 0; f < 6; f++) for (int k = 0; k < 4; k++) {
                int[] c = corners[f < 4 ? k : 3 - k];
                float[] d = dir(f, c[0], c[1]);
                float tu = (f % 3 + (c[0] < 0 ? e : 1 - e)) / 3f, tv = (f / 3 + (c[1] < 0 ? e : 1 - e)) / 2f;
                b.addVertex(d[0] * s, d[1] * s, d[2] * s).setUv(tu, tv).setColor(0xFFFFFFFF);
            }
            try (MeshData m = b.buildOrThrow()) { return box = RenderSystem.getDevice().createBuffer(() -> "qeekers_sky", GpuBuffer.USAGE_VERTEX, m.vertexBuffer()); }
        }
    }

    /** Langsame Drehung des Himmels. */
    public static float angle() { return (float) ((System.currentTimeMillis() % 1_800_000L) / 1_800_000d * Math.PI * 2); }
}
