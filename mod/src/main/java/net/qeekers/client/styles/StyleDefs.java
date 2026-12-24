package net.qeekers.client.styles;

import net.qeekers.client.QeekersConfig;

import java.util.List;

/** Alle Kacheln im Styles-Menü. Ohne Minecraft-Code, für jede Version gleich. */
public final class StyleDefs {
    /** values[0] ist immer „aus“ oder „normal“. */
    public record Opt(String key, String name, int def, String hint, String... values) {}

    public static final List<Opt> ALL = List.of(
        new Opt("crystal", "Kristalle", 0, "Macht End-Kristalle kleiner, damit du mehr siehst.", "Normal", "75 %", "50 %"),
        new Opt("totem", "Totem", 0, "Totem kleiner in der Hand oder ohne die große Animation.", "Normal", "Klein", "Ohne Pop", "Klein, ohne Pop"),
        new Opt("drop", "Drop-Schutz", 0, "Werkzeug, Waffen und Rüstung fallen erst beim zweiten Druck.", "Aus", "An"),
        new Opt("loot", "Loot-Größe", 0, "Wie groß Sachen am Boden aussehen.", "Normal", "50 %", "150 %", "200 %"),
        new Opt("kill", "Kill-Effekt", 0, "Kommt, wenn du jemanden besiegst. Nur du siehst ihn.", "Aus", "Blitz", "Herzen", "Flammen", "Seelen", "Totem", "Feuerwerk"),
        new Opt("mace", "Mace-Effekt", 0, "Kommt bei einem Treffer mit der Mace aus der Luft.", "Aus", "Schockwelle", "Flammenring", "Sternenring"),
        new Opt("hit", "Treffer-Effekt", 0, "Kommt bei jedem Treffer. Nur du siehst ihn.", "Aus", "Funken", "Herzen", "Schnee", "Glitzer"),
        new Opt("hitcolor", "Trefferfarbe", 0, "In dieser Farbe leuchten getroffene Gegner.", "Rot", "Blau", "Lila", "Pink", "Gold", "Grün", "Weiß"),
        new Opt("blast", "Blast Prot", 0, "Hebt deine Rüstung mit Explosionsschutz im Inventar hervor.", "Aus", "Aqua", "Gold", "Lila", "Grün"),
        new Opt("armor", "Rüstungs-HUD", 0, "Zeigt links, wie viel deine Rüstung noch aushält.", "Aus", "An"),
        new Opt("zoom", "Zoom", 2, "Taste C gedrückt halten.", "Aus", "2x", "3x", "4x", "6x"),
        new Opt("theme", "Design", 0, "Farben und Animation von diesem Menü.", Themes.names()));

    /** Steht im Rechts-Shift-Menü auf der Seite „Sortieren“. */
    public static final Opt SORT = new Opt("sort", "Blöcke sortieren", 1, "", "Aus", "Blöcke zuerst", "Nach Farbe", "Nach Name");

    public static final int[] BLAST = {0, 0xFF35E0E6, 0xFFFFC83A, 0xFFB26BFF, 0xFF4BE07A};
    private static final int[] HIT = {0, 0x3A6BFF, 0x9A3BFF, 0xFF4FA8, 0xFFB520, 0x2FD35A, 0xFFFFFF};
    private static final float[] CRYSTAL = {1f, 0.75f, 0.5f}, LOOT = {1f, 0.5f, 1.5f, 2f}, ZOOM = {1f, 2f, 3f, 4f, 6f};

    private StyleDefs() {}

    public static Opt opt(String key) { if (key.equals("sort")) return SORT; for (Opt o : ALL) if (o.key().equals(key)) return o; throw new IllegalArgumentException(key); }

    public static int get(String key) {
        Opt o = opt(key); Integer v = QeekersConfig.get().styles.get(key);
        return v == null || v < 0 || v >= o.values().length ? o.def() : v;
    }

    public static void step(String key, int by) {
        int n = opt(key).values().length;
        QeekersConfig.get().styles.put(key, Math.floorMod(get(key) + by, n));
    }

    public static float crystal() { return CRYSTAL[get("crystal")]; }
    public static float loot() { return LOOT[get("loot")]; }
    public static boolean totemSmall() { int t = get("totem"); return t == 1 || t == 3; }
    public static boolean totemNoPop() { return get("totem") >= 2; }

    /** Farbe getroffener Gegner. Bis 1.21.1 will Minecraft Blau und Rot vertauscht (alt = Wert aus Minecraft). */
    public static int hitColor(int alt) {
        int c = HIT[get("hitcolor")];
        if (c == 0) return alt;
        if (alt == -1308622593) c = (c & 0xFF) << 16 | c & 0xFF00 | c >> 16 & 0xFF;
        return 0xB2000000 | c;
    }

    /** Reihenfolge nach Farbe: Rot, Orange, Gelb, Grün, Blau, Lila, Pink, danach Weiß über Grau bis Schwarz. */
    public static int hue(int rgb) {
        int r = rgb >> 16 & 255, g = rgb >> 8 & 255, b = rgb & 255, max = Math.max(r, Math.max(g, b)), d = max - Math.min(r, Math.min(g, b));
        if (d * 100 <= max * 18) return 1000 + 255 - max;
        float h = max == r ? (g - b) / (float) d : max == g ? 2 + (b - r) / (float) d : 4 + (r - g) / (float) d;
        return Math.floorMod(Math.round(h * 2), 12) * 10 + (255 - max) / 32;
    }

    private static float zoomNow = 1f;
    private static long zoomAt;
    /** Aus dem Tick: ist die Zoom-Taste gedrückt? */
    public static boolean zoomKey;
    /** Teiler fürs Sichtfeld, gleitet in etwa einer Zehntelsekunde hin und zurück. */
    public static float zoom() {
        float to = zoomKey ? ZOOM[get("zoom")] : 1f; long t = System.nanoTime();
        float dt = Math.min(0.1f, (t - zoomAt) / 1e9f); zoomAt = t;
        zoomNow += (to - zoomNow) * (float) (1 - Math.exp(-dt * 18));
        if (Math.abs(zoomNow - to) < 0.005f) zoomNow = to;
        return zoomNow;
    }
}
