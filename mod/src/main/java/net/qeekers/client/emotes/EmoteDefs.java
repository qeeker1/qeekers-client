package net.qeekers.client.emotes;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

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

    public record Frame(float t, float[][] rot, float y) {}
    public record Cue(float t, String sound) {}
    public record Emote(String id, String name, boolean loop, boolean step, float duration, List<Frame> frames, List<Cue> sounds) {}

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
                    float[][] rot = new float[6][3];
                    for (int i = 0; i < 6; i++) {
                        if (f.has(BONES[i])) {
                            JsonArray a = f.getAsJsonArray(BONES[i]);
                            for (int k = 0; k < 3; k++) rot[i][k] = a.get(k).getAsFloat();
                        }
                    }
                    frames.add(new Frame(f.get("t").getAsFloat(), rot, f.has("y") ? f.get("y").getAsFloat() : 0f));
                }
                String id = o.get("id").getAsString();
                List<Cue> cues = new ArrayList<>();
                if (o.has("sounds")) for (JsonElement ce : o.getAsJsonArray("sounds")) {
                    JsonObject c = ce.getAsJsonObject();
                    cues.add(new Cue(c.get("t").getAsFloat(), c.get("s").getAsString()));
                }
                EMOTES.put(id, new Emote(id, o.get("name").getAsString(), o.has("loop") && o.get("loop").getAsBoolean(),
                        o.has("step") && o.get("step").getAsBoolean(), o.get("duration").getAsFloat(), frames, List.copyOf(cues)));
            }
        } catch (Exception e) {
            System.err.println("[Qeekers] emotes.json konnte nicht geladen werden: " + e);
        }
    }

    /** Pose zum Zeitpunkt t (Sekunden): 6 Knochen x 3 Winkel in Grad (Launcher-Raum) + Höhenversatz an Index [6][0]. */
    public static float[][] pose(Emote e, float t) {
        List<Frame> fr = e.frames();
        if (e.loop()) t = t % e.duration();
        t = Math.min(t, e.duration());
        int i = 0;
        while (i < fr.size() - 2 && fr.get(i + 1).t() <= t) i++;
        Frame a = fr.get(i), b = fr.get(Math.min(i + 1, fr.size() - 1));
        float k = b.t() > a.t() ? (t - a.t()) / (b.t() - a.t()) : 0f;
        k = Math.max(0f, Math.min(1f, k));
        k = e.step() ? (k < 0.85f ? 0f : (k - 0.85f) / 0.15f) : (float) (0.5 - 0.5 * Math.cos(Math.PI * k));
        float[][] out = new float[7][3];
        for (int bI = 0; bI < 6; bI++)
            for (int j = 0; j < 3; j++) out[bI][j] = a.rot()[bI][j] + (b.rot()[bI][j] - a.rot()[bI][j]) * k;
        out[6][0] = a.y() + (b.y() - a.y()) * k;
        return out;
    }

    private EmoteDefs() {}
}
