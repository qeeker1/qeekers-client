package net.qeekers.client.cosmetics;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.qeekers.client.QeekersClient;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Liest assets/qeekers/cosmetics.json (dieselbe Datei wie im Launcher). */
public final class CosmeticDefs {
    public record Part(float x, float y, float z, float w, float h, float d,
                       float r, float g, float b, float a, boolean glow, float rx, float ry, float rz) {}

    /** Schwingen um eine Achse (0 = x, 1 = y, 2 = z). */
    /** shape: 0 sine, 1 flap (Flügelschlag), 2 noise (organisch). move/moveSpeed: stärker/schneller beim Laufen. */
    public record Osc(int axis, float amp, float speed, float phase, int shape, float move, float moveSpeed) {}

    /** Texturierter Würfel. faces: Seite (f b l r t d) -> {u, v, w, h} in Texeln; fehlende Seite = null. glow: Seite hat leuchtende Pixel. */
    public record Cube(float x, float y, float z, float w, float h, float d, float rx, float ry, float rz, float[][] faces, boolean[] glow) {}

    /** bone: head | body | armL | armR | legL | legR (null = nach Slot) */
    public record Group(float px, float py, float pz, float rx, float ry, float rz,
                        List<Osc> osc, float spin, float bobAmp, float bobSpeed, float pulse, int parent, String bone,
                        List<Part> parts, List<Cube> cubes, float scale, float fallDist, float fallSpeed, float fallPhase, float[] moveRot) {}

    /** tex: Name der Textur unter assets/qeekers/textures/cosmetics (null = nur Farbwürfel). cutout: Textur ohne halb durchsichtige Pixel (viel schneller). */
    public record Def(String id, String slot, String particle, List<Group> groups, String tex, int texW, int texH, boolean emissive, Overlay overlay, boolean cutout) {}

    /** Farbverlauf direkt auf dem Skin. cols: Farben (0..1, sRGB) als Schleife; speed: Durchläufe pro Sekunde. */
    public record Overlay(float[][] cols, float speed, float strength, boolean shine) {}

    public static final String SIDES = "fblrtd";

    private static final Map<String, Def> DEFS = new HashMap<>();

    private CosmeticDefs() {}

    private static final Map<String, String> NAMES = new HashMap<>();

    public static String name(String id) { return NAMES.getOrDefault(id, id); }

    public static Def get(String id) { return DEFS.get(id); }

    public static void load() {
        try (InputStream in = CosmeticDefs.class.getResourceAsStream("/assets/qeekers/cosmetics.json")) {
            if (in == null) { QeekersClient.LOGGER.warn("cosmetics.json fehlt in der Mod"); return; }
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            for (JsonElement e : root.getAsJsonArray("cosmetics")) {
                JsonObject o = e.getAsJsonObject();
                List<Group> groups = new ArrayList<>();
                if (o.has("groups")) for (JsonElement ge : o.getAsJsonArray("groups")) groups.add(group(ge.getAsJsonObject()));
                String particle = o.has("particle") ? o.get("particle").getAsString() : null;
                String tex = o.has("tex") ? o.get("tex").getAsString() : null;
                int tw = 1, th = 1;
                if (o.has("texSize")) { tw = o.getAsJsonArray("texSize").get(0).getAsInt(); th = o.getAsJsonArray("texSize").get(1).getAsInt(); }
                boolean emi = o.has("emissive") && o.get("emissive").getAsBoolean();
                Overlay ov = null;
                if (o.has("overlay")) {
                    JsonObject oo = o.getAsJsonObject("overlay");
                    JsonArray ca = oo.getAsJsonArray("colors");
                    float[][] cols = new float[Math.min(6, ca.size())][];
                    for (int i = 0; i < cols.length; i++) {
                        int rgb = Integer.parseInt(ca.get(i).getAsString().substring(1), 16);
                        cols[i] = new float[]{((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f};
                    }
                    ov = new Overlay(cols, oo.has("speed") ? oo.get("speed").getAsFloat() : 0.12f,
                            oo.has("strength") ? oo.get("strength").getAsFloat() : 0.86f, oo.has("shine") && oo.get("shine").getAsBoolean());
                }
                if (o.has("name")) NAMES.put(o.get("id").getAsString(), o.get("name").getAsString());
                DEFS.put(o.get("id").getAsString(), new Def(o.get("id").getAsString(), o.get("slot").getAsString(), particle, groups, tex, tw, th, emi, ov, o.has("cut") && o.get("cut").getAsBoolean()));
            }
            QeekersClient.LOGGER.info("{} Cosmetics geladen", DEFS.size());
        } catch (Exception ex) {
            QeekersClient.LOGGER.error("cosmetics.json konnte nicht gelesen werden", ex);
        }
    }

    private static float[] vec(JsonObject o, String key, float def) {
        if (!o.has(key)) return new float[]{def, def, def};
        JsonArray a = o.getAsJsonArray(key);
        return new float[]{a.get(0).getAsFloat(), a.get(1).getAsFloat(), a.get(2).getAsFloat()};
    }

    private static Group group(JsonObject g) {
        float[] p = vec(g, "pivot", 0), r = vec(g, "rot", 0);
        float bobAmp = 0, bobSpeed = 0;
        if (g.has("bob")) { bobAmp = g.getAsJsonObject("bob").get("amp").getAsFloat(); bobSpeed = g.getAsJsonObject("bob").get("speed").getAsFloat(); }
        float spin = g.has("spin") ? g.get("spin").getAsFloat() : 0;
        float pulse = g.has("pulse") ? g.get("pulse").getAsFloat() : 0;
        List<Osc> osc = new ArrayList<>();
        if (g.has("osc")) for (JsonElement oe : g.getAsJsonArray("osc")) {
            JsonObject o = oe.getAsJsonObject();
            int axis = "xyz".indexOf(o.get("axis").getAsString());
            String shp = o.has("shape") ? o.get("shape").getAsString() : "sine";
            osc.add(new Osc(Math.max(0, axis), o.get("amp").getAsFloat(), o.get("speed").getAsFloat(), o.has("phase") ? o.get("phase").getAsFloat() : 0,
                    "flap".equals(shp) ? 1 : "noise".equals(shp) ? 2 : 0,
                    o.has("move") ? o.get("move").getAsFloat() : 0, o.has("moveSpeed") ? o.get("moveSpeed").getAsFloat() : 0));
        }
        List<Part> parts = new ArrayList<>();
        if (g.has("parts")) for (JsonElement pe : g.getAsJsonArray("parts")) {
            JsonObject o = pe.getAsJsonObject();
            float[] f = vec(o, "from", 0), s = vec(o, "size", 0), rot = vec(o, "rot", 0);
            int rgb = Integer.parseInt(o.get("color").getAsString().substring(1), 16);
            float alpha = o.has("opacity") ? o.get("opacity").getAsFloat() : 1f;
            boolean glow = o.has("glow") && o.get("glow").getAsBoolean();
            parts.add(new Part(f[0], f[1], f[2], s[0], s[1], s[2],
                    ((rgb >> 16) & 255) / 255f, ((rgb >> 8) & 255) / 255f, (rgb & 255) / 255f, alpha, glow, rot[0], rot[1], rot[2]));
        }
        List<Cube> cubes = new ArrayList<>();
        if (g.has("cubes")) for (JsonElement ce : g.getAsJsonArray("cubes")) {
            JsonObject o = ce.getAsJsonObject();
            float[] f = vec(o, "from", 0), s = vec(o, "size", 0), rot = vec(o, "rot", 0);
            float[][] faces = new float[6][];
            JsonObject fo = o.getAsJsonObject("faces");
            for (int i = 0; i < 6; i++) {
                String k = String.valueOf(SIDES.charAt(i));
                if (fo != null && fo.has(k)) {
                    JsonArray a = fo.getAsJsonArray(k);
                    faces[i] = new float[]{a.get(0).getAsFloat(), a.get(1).getAsFloat(), a.get(2).getAsFloat(), a.get(3).getAsFloat()};
                }
            }
            boolean[] glow = new boolean[6];
            String lit = o.has("e") ? o.get("e").getAsString() : "";
            for (int i = 0; i < 6; i++) glow[i] = lit.indexOf(SIDES.charAt(i)) >= 0;
            cubes.add(new Cube(f[0], f[1], f[2], s[0], s[1], s[2], rot[0], rot[1], rot[2], faces, glow));
        }
        int parent = g.has("parent") ? g.get("parent").getAsInt() : -1;
        String bone = g.has("bone") ? g.get("bone").getAsString() : null;
        float scale = g.has("scale") ? g.get("scale").getAsFloat() : 1f;
        float fd = 0, fs = 0, fp = 0;
        if (g.has("fall")) { JsonObject f = g.getAsJsonObject("fall"); fd = f.get("dist").getAsFloat(); fs = f.get("speed").getAsFloat(); fp = f.get("phase").getAsFloat(); }
        float[] mr = vec(g, "moveRot", 0);
        return new Group(p[0], p[1], p[2], r[0], r[1], r[2], List.copyOf(osc), spin, bobAmp, bobSpeed, pulse, parent, bone, parts, cubes, scale, fd, fs, fp, mr);
    }
}
