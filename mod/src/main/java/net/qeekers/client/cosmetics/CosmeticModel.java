package net.qeekers.client.cosmetics;

import org.joml.Matrix4f;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.function.IntFunction;

/**
 * Fertig ausgerechnetes Modell eines Cosmetics. Die Ecken jeder Gruppe stehen einmalig in einem Feld, pro Bild wird nur
 * noch je Gruppe eine Matrix berechnet und alles in einem Rutsch gezeichnet (statt eines Auftrags je Gruppe).
 */
public final class CosmeticModel {
    /** Werte je Fläche: 4 Ecken (x y z u v), Normale, Farbe (r g b a), leuchtet. */
    public static final int Q = 28;
    public static final int FREE = 0, HEAD = 1, BODY = 2, ARM_L = 3, ARM_R = 4, LEG_L = 5, LEG_R = 6;
    private static final java.util.Set<String> FREE_SLOTS = java.util.Set.of("effect", "aura", "buddy"); // Boden, Aura und Begleiter kippen nicht mit dem Körper
    private static final java.util.Set<String> HEAD_SLOTS = java.util.Set.of("hat", "bandana", "face", "head");
    private static final float R = (float) (Math.PI / 180);
    private static final Map<String, CosmeticModel> CACHE = new HashMap<>();

    public final CosmeticDefs.Def def;
    /** Flächen je Gruppe: Textur, nur leuchtende Texturteile, deckende und durchsichtige Farbwürfel (null = keine). */
    public final float[][] color, glow, solid, clear;
    public final boolean hasColor, hasGlow, hasSolid, hasClear;
    private final CosmeticDefs.Group[] g;
    private final int[] bone;
    /** Um so viel schneller schlägt das ganze Modell beim Rennen. Ein Wert für alle Achsen, sonst laufen sie mit der Zeit auseinander. */
    private final float tempo;

    public static CosmeticModel of(CosmeticDefs.Def def) { return CACHE.computeIfAbsent(def.id(), k -> new CosmeticModel(def)); }

    private CosmeticModel(CosmeticDefs.Def def) {
        this.def = def;
        List<CosmeticDefs.Group> gs = def.groups();
        int n = gs.size();
        g = gs.toArray(new CosmeticDefs.Group[0]);
        bone = new int[n];
        color = new float[n][]; glow = new float[n][]; solid = new float[n][]; clear = new float[n][];
        float mt = 0;
        for (CosmeticDefs.Group q : gs) for (CosmeticDefs.Osc o : q.osc()) mt = Math.max(mt, o.moveSpeed());
        tempo = mt;
        boolean hc = false, hg = false, hs = false, hl = false;
        for (int i = 0; i < n; i++) {
            String b = g[i].bone();
            bone[i] = b == null ? (HEAD_SLOTS.contains(def.slot()) ? HEAD : FREE_SLOTS.contains(def.slot()) ? FREE : BODY)
                    : switch (b) { case "head" -> HEAD; case "armL" -> ARM_L; case "armR" -> ARM_R; case "legL" -> LEG_L; case "legR" -> LEG_R; default -> BODY; };
            if (def.tex() != null && !g[i].cubes().isEmpty()) {
                color[i] = cubes(g[i].cubes(), def, false);
                if (def.emissive()) glow[i] = cubes(g[i].cubes(), def, true);
            }
            solid[i] = parts(g[i].parts(), false);
            clear[i] = parts(g[i].parts(), true);
            hc |= color[i] != null; hg |= glow[i] != null; hs |= solid[i] != null; hl |= clear[i] != null;
        }
        hasColor = hc; hasGlow = hg; hasSolid = hs; hasClear = hl;
    }

    // Ecken je Seite (von außen gesehen: oben links, unten links, unten rechts, oben rechts) + Normale – wie viewer.js
    private static final float[][][] FACE = {
        {{0, 1, 1}, {0, 0, 1}, {1, 0, 1}, {1, 1, 1}, {0, 0, 1}},     // f
        {{1, 1, 0}, {1, 0, 0}, {0, 0, 0}, {0, 1, 0}, {0, 0, -1}},    // b
        {{1, 1, 1}, {1, 0, 1}, {1, 0, 0}, {1, 1, 0}, {1, 0, 0}},     // l
        {{0, 1, 0}, {0, 0, 0}, {0, 0, 1}, {0, 1, 1}, {-1, 0, 0}},    // r
        {{0, 1, 0}, {0, 1, 1}, {1, 1, 1}, {1, 1, 0}, {0, 1, 0}},     // t
        {{0, 0, 1}, {0, 0, 0}, {1, 0, 0}, {1, 0, 1}, {0, -1, 0}},    // d
    };
    private static final int[][] TC = {{0, 0}, {0, 1}, {1, 1}, {1, 0}};

    private static int side(float[] o, int p, int s, Matrix4f m, float w, float h, float d, float u0, float v0, float u1, float v1, float r, float gr, float b, float a, float lit) {
        float[][] f = FACE[s];
        org.joml.Vector3f v = new org.joml.Vector3f();
        for (int i = 0; i < 4; i++) {
            m.transformPosition((f[i][0] - 0.5f) * w, (f[i][1] - 0.5f) * h, (f[i][2] - 0.5f) * d, v);
            o[p++] = v.x; o[p++] = v.y; o[p++] = v.z; o[p++] = TC[i][0] == 0 ? u0 : u1; o[p++] = TC[i][1] == 0 ? v0 : v1;
        }
        m.transformDirection(f[4][0], f[4][1], f[4][2], v);
        o[p++] = v.x; o[p++] = v.y; o[p++] = v.z; o[p++] = r; o[p++] = gr; o[p++] = b; o[p++] = a; o[p++] = lit;
        return p;
    }

    private static Matrix4f place(float x, float y, float z, float w, float h, float d, float rx, float ry, float rz) {
        return new Matrix4f().translate(x + w / 2, y + h / 2, z + d / 2).rotateX(rx * R).rotateY(ry * R).rotateZ(rz * R);
    }

    private static float[] cubes(List<CosmeticDefs.Cube> cs, CosmeticDefs.Def def, boolean onlyGlow) {
        int n = 0;
        for (CosmeticDefs.Cube c : cs) for (int s = 0; s < 6; s++) if (c.faces()[s] != null && (!onlyGlow || c.glow()[s])) n++;
        if (n == 0) return null;
        float[] o = new float[n * Q];
        int p = 0;
        for (CosmeticDefs.Cube c : cs) {
            Matrix4f m = place(c.x(), c.y(), c.z(), c.w(), c.h(), c.d(), c.rx(), c.ry(), c.rz());
            for (int s = 0; s < 6; s++) {
                float[] uv = c.faces()[s];
                if (uv == null || onlyGlow && !c.glow()[s]) continue;
                p = side(o, p, s, m, c.w(), c.h(), c.d(), uv[0] / def.texW(), uv[1] / def.texH(), (uv[0] + uv[2]) / def.texW(), (uv[1] + uv[3]) / def.texH(), 1, 1, 1, 1, onlyGlow ? 1 : 0);
            }
        }
        return o;
    }

    private static float[] parts(List<CosmeticDefs.Part> ps, boolean see) {
        int n = 0;
        for (CosmeticDefs.Part q : ps) if (q.a() < 1f == see) n += 6;
        if (n == 0) return null;
        float[] o = new float[n * Q];
        int p = 0;
        for (CosmeticDefs.Part q : ps) {
            if (q.a() < 1f != see) continue;
            Matrix4f m = place(q.x(), q.y(), q.z(), q.w(), q.h(), q.d(), q.rx(), q.ry(), q.rz());
            for (int s = 0; s < 6; s++) p = side(o, p, s, m, q.w(), q.h(), q.d(), 0, 0, 1, 1, q.r(), q.g(), q.b(), q.a(), q.glow() ? 1 : 0);
        }
        return o;
    }

    /** Gleiche Formen wie wave() in viewer.js. */
    private static float wave(int shape, double x) {
        if (shape == 1) {
            double p = ((x / (Math.PI * 2)) % 1 + 1) % 1;
            return (float) (p < 0.35 ? Math.cos(Math.PI * p / 0.35) : -Math.cos(Math.PI * (p - 0.35) / 0.65));
        }
        if (shape == 2) return (float) ((Math.sin(x) + 0.5 * Math.sin(2.3 * x + 1.7) + 0.25 * Math.sin(4.1 * x + 3.1)) / 1.75);
        return (float) Math.sin(x);
    }

    /** Matrix jeder Gruppe für dieses Bild. bones liefert die Matrix des Knochens (Launcher-Raum: y hoch, z vorne, Pixel). */
    public Matrix4f[] pose(IntFunction<Matrix4f> bones, float dy, double t, Motion mo) {
        Matrix4f[] w = new Matrix4f[g.length];
        for (int i = 0; i < g.length; i++) {
            CosmeticDefs.Group q = g[i];
            Matrix4f m = q.parent() >= 0 && q.parent() < i ? new Matrix4f(w[q.parent()]) : new Matrix4f(bones.apply(bone[i])).translate(0, dy, 0);
            float y = q.py();
            if (q.bobAmp() != 0) y += (float) Math.sin(t * q.bobSpeed() * 2) * q.bobAmp();
            if (q.fallDist() > 0) y -= Math.signum(q.fallSpeed()) * (float) ((t * Math.abs(q.fallSpeed()) + q.fallPhase() * q.fallDist()) % q.fallDist()); // < 0 = steigt
            float rx = q.rx() + q.moveRot()[0] * mo.now, ry = q.ry() + (float) (t * q.spin() % 360) + q.moveRot()[1] * mo.now, rz = q.rz() + q.moveRot()[2] * mo.now;
            for (CosmeticDefs.Osc o : q.osc()) {
                float a = wave(o.shape(), (t + (o.shape() == 2 ? o.moveSpeed() : tempo) * mo.run) * o.speed() * 2 + o.phase()) * o.amp() * (1 + o.move() * mo.now);
                if (o.axis() == 0) rx += a; else if (o.axis() == 1) ry += a; else rz += a;
            }
            m.translate(q.px(), y, q.pz());
            if (rx != 0) m.rotateX(rx * R);
            if (ry != 0) m.rotateY(ry * R);
            if (rz != 0) m.rotateZ(rz * R);
            if (q.scale() != 1f) m.scale(q.scale());
            w[i] = m;
        }
        return w;
    }

    /** Leuchtstärke je Gruppe (pulsiert). */
    public float[] pulse(double t) {
        float[] k = new float[g.length];
        for (int i = 0; i < k.length; i++) k[i] = g[i].pulse() == 0 ? 1f : 0.7f + 0.3f * (float) Math.sin(t * g[i].pulse() * 2);
        return k;
    }

    /**
     * Laufbewegung eines Spielers. now: 0 = steht, 1 = rennt (geglättet). run: aufsummierte Laufzeit, damit schnelleres
     * Flattern beim Laufen fließend läuft. (Zeit mal Tempo zu rechnen ließ die Flügel springen.)
     * Zweimal geglättet: beim Anstoßen an Blöcke wechselt das Tempo ständig zwischen 0 und voll, das darf man nicht sehen.
     */
    public static final class Motion {
        public float now;
        public double run;
        private float soft;
        private double last = Double.NaN;

        private static final Map<UUID, Motion> ALL = new HashMap<>();

        public static Motion of(UUID id, double t, float speed) {
            if (ALL.size() > 500) ALL.clear();
            Motion m = ALL.computeIfAbsent(id, k -> new Motion());
            m.step(t, speed);
            return m;
        }

        void step(double t, float speed) {
            double dt = t - last;
            if (dt <= 0 && dt > -1) return; // gleiches Bild, oder Vorschau im Menü, die ein Stück vorausläuft
            last = t;
            if (!(dt > 0)) return;          // erstes Bild oder neue Welt
            dt = Math.min(dt, 0.1);
            float k = (float) (1 - Math.exp(-dt * 2.5));
            soft += (Math.min(1f, speed) - soft) * k;
            now += (soft - now) * k;
            run += now * dt;
        }
    }
}
