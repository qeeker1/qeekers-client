package net.qeekers.client.emotes;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Lädt assets/qeekers/emotes.json (gleiche Datei wie im Launcher) und berechnet Posen. */
public final class EmoteDefs {
    /** Reihenfolge der Knochen in einer Pose. */
    public static final String[] BONES = {"head", "body", "armL", "armR", "legL", "legR"};
    private static final String[] ROOT = {"y", "x", "z", "lean", "turn", "tilt"};

    /** 8 Zeilen: 6 Knochen, dann Versatz [y, x, z] und Drehung der ganzen Figur [lean, turn, tilt]. */
    public record Frame(float t, float[][] rot) {}
    public record Cue(float t, String sound) {}
    public record Emote(String id, String name, boolean loop, boolean step, boolean flow, float duration, List<Frame> frames, List<Cue> sounds) {}

    private static final Map<String, Emote> EMOTES = new HashMap<>();

    public static Emote get(String id) { return id == null ? null : EMOTES.get(id); }

    public static List<Emote> all() {
        List<Emote> l = new ArrayList<>(EMOTES.values());
        l.sort(java.util.Comparator.comparing(Emote::name));
        return l;
    }

    public static void load() {
        try (InputStream in = EmoteDefs.class.getResourceAsStream("/assets/qeekers/emotes.json")) {
            if (in == null) return;
            JsonObject root = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
            for (JsonElement el : root.getAsJsonArray("emotes")) {
                JsonObject o = el.getAsJsonObject();
                List<Frame> frames = new ArrayList<>();
                for (JsonElement fe : o.getAsJsonArray("frames")) {
                    JsonObject f = fe.getAsJsonObject();
                    float[][] rot = new float[8][3];
                    for (int i = 0; i < 6; i++) {
                        if (f.has(BONES[i])) {
                            JsonArray a = f.getAsJsonArray(BONES[i]);
                            for (int k = 0; k < 3; k++) rot[i][k] = a.get(k).getAsFloat();
                        }
                    }
                    for (int k = 0; k < 6; k++) if (f.has(ROOT[k])) rot[6 + k / 3][k % 3] = f.get(ROOT[k]).getAsFloat();
                    frames.add(new Frame(f.get("t").getAsFloat(), rot));
                }
                String id = o.get("id").getAsString();
                List<Cue> cues = new ArrayList<>();
                if (o.has("sounds")) for (JsonElement ce : o.getAsJsonArray("sounds")) {
                    JsonObject c = ce.getAsJsonObject();
                    cues.add(new Cue(c.get("t").getAsFloat(), c.get("s").getAsString()));
                }
                EMOTES.put(id, new Emote(id, o.get("name").getAsString(), o.has("loop") && o.get("loop").getAsBoolean(),
                        o.has("step") && o.get("step").getAsBoolean(), o.has("flow") && o.get("flow").getAsBoolean(), o.get("duration").getAsFloat(), frames, List.copyOf(cues)));
            }
        } catch (Exception e) {
            System.err.println("[Qeekers] emotes.json konnte nicht geladen werden: " + e);
        }
    }

    /** Pose zum Zeitpunkt t (Sekunden), Aufbau wie Frame.rot, Winkel in Grad im Launcher-Raum. Gleiche Rechnung wie viewer.js. */
    public static float[][] pose(Emote e, float t) {
        List<Frame> fr = e.frames();
        int n = fr.size();
        if (e.loop()) t = t % e.duration();
        t = Math.min(t, e.duration());
        int i = 0;
        while (i < n - 2 && fr.get(i + 1).t() <= t) i++;
        int j = Math.min(i + 1, n - 1);
        Frame a = fr.get(i), b = fr.get(j);
        float h = b.t() - a.t(), k = h > 0 ? Math.max(0f, Math.min(1f, (t - a.t()) / h)) : 0f;
        float[][] A = a.rot(), B = b.rot(), out = new float[8][3];
        if (e.flow() && h > 0) {   // fließend: Hermite-Kurve durch alle Posen
            boolean w = e.loop();
            float[][] F = fr.get(0).rot(), L = fr.get(n - 1).rot();
            float[][] P = (i > 0 ? fr.get(i - 1) : w ? fr.get(n - 2) : a).rot(), Q = (j < n - 1 ? fr.get(j + 1) : w ? fr.get(1) : b).rot();
            float hp = i > 0 ? a.t() - fr.get(i - 1).t() : w ? e.duration() - fr.get(n - 2).t() : 0;
            float hq = j < n - 1 ? fr.get(j + 1).t() - b.t() : w ? fr.get(1).t() - fr.get(0).t() : 0;
            float k2 = k * k, k3 = k2 * k;
            for (int r = 0; r < 8; r++) for (int c = 0; c < 3; c++) {
                float p = i > 0 || !w ? P[r][c] : P[r][c] - L[r][c] + F[r][c], q = j < n - 1 || !w ? Q[r][c] : Q[r][c] - F[r][c] + L[r][c];
                float ma = hp > 0 ? (B[r][c] - p) / (hp + h) * h : 0, mb = hq > 0 ? (q - A[r][c]) / (h + hq) * h : 0;
                out[r][c] = (2 * k3 - 3 * k2 + 1) * A[r][c] + (k3 - 2 * k2 + k) * ma + (3 * k2 - 2 * k3) * B[r][c] + (k3 - k2) * mb;
            }
            return out;
        }
        k = e.step() ? (k < 0.85f ? 0f : (k - 0.85f) / 0.15f) : (float) (0.5 - 0.5 * Math.cos(Math.PI * k));
        for (int r = 0; r < 8; r++) for (int c = 0; c < 3; c++) out[r][c] = A[r][c] + (B[r][c] - A[r][c]) * k;
        return out;
    }

    private static final Vector3f[] HANG = {null, null, new Vector3f(5, -2, 0), new Vector3f(-5, -2, 0), new Vector3f(1.9f, -12, 0), new Vector3f(-1.9f, -12, 0)};

    /** Wie weit Arm oder Bein i mitwandert, wenn sich der Körper neigt (Modell-Raum: y und z gespiegelt). */
    public static Vector3f shift(float[][] p, int i) {
        if (i < 2) return new Vector3f();
        float d = (float) (Math.PI / 180);
        Vector3f v = new Quaternionf().rotationZYX(p[1][2] * d, p[1][1] * d, p[1][0] * d).transform(new Vector3f(HANG[i])).sub(HANG[i]);
        return v.set(v.x, -v.y, -v.z);
    }

    /** Bewegt die ganze Figur (nach setupTransforms: y hoch, Blickrichtung -z, Einheit Blöcke). */
    public static void root(float[][] p, java.util.function.Consumer<Vector3f> translate, java.util.function.Consumer<Quaternionf> rotate) {
        float d = (float) (Math.PI / 180), s = 0.9375f / 16f, c = 14 * s;
        translate.accept(new Vector3f(-p[6][1] * s, p[6][0] * s + c, -p[6][2] * s));
        rotate.accept(new Quaternionf().rotationYXZ(p[7][1] * d, -p[7][0] * d, -p[7][2] * d));
        translate.accept(new Vector3f(0, -c, 0));
    }

    private EmoteDefs() {}
}
