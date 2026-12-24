package net.qeekers.client.styles;

import java.time.LocalDate;
import java.util.Random;

/** Designs fürs Styles-Menü: Farben und Teilchen aus einzelnen Pixeln. Ohne Minecraft-Code. */
public final class Themes {
    public interface Px { void fill(int x1, int y1, int x2, int y2, int col); }

    /** main = Kachel, accent = Schrift und Linien, a/b/c = Farben im Muster. up = steigt auf statt zu fallen. */
    public record Theme(String name, int main, int accent, int a, int b, int c, boolean up, String... art) {
        /** Helle Kacheln brauchen dunkle Schrift. */
        public boolean bright() { return (main >> 8 & 255) > 200; }
    }

    public static final Theme[] ALL = {
        new Theme("Weiß", 0xF4F5F8, 0xFFFFFF, 0xFFFFFF, 0xDCE4F2, 0, false, "..aa", ".ab.", "aba.", ".aba", ".ba.", "aa..", "a..."),
        new Theme("Kirschblüte", 0x8E3B63, 0xFFB7D5, 0xFF9CC4, 0xFFD6E7, 0, false, ".aa.", "abba", "abb.", ".a.."),
        new Theme("Ozean", 0x127C8E, 0x8DF3F0, 0xB9FBFF, 0xFFFFFF, 0, true, ".aaa.", "ab..a", "a...a", "a...a", ".aaa."),
        new Theme("Silvester", 0x4A3A12, 0xFFE08A, 0, 0, 0, true),
        new Theme("Honig", 0x9A5B0C, 0xFFD27A, 0xFFA51E, 0xFFD36B, 0, false, ".aaa.", "abbba", "abaaa", "aaaaa", ".aaa."),
        new Theme("Amethyst", 0x54309A, 0xD9B8FF, 0xB07BFF, 0xE8D4FF, 0, false, "..a..", ".aba.", ".abaa", ".abaa", "..a.."),
        new Theme("Eis", 0x2B6FA8, 0xC8EEFF, 0xE9FAFF, 0xFFFFFF, 0, false, "a.a.a", ".aba.", "abbba", ".aba.", "a.a.a"),
        new Theme("Redstone", 0x8A1420, 0xFF8F8F, 0xFF3B3B, 0xFFB0A0, 0, true, ".a.", "aba", ".a."),
        new Theme("Smaragd", 0x0F7A42, 0x9CFFC4, 0x2EE57E, 0xC6FFDD, 0, false, ".aa.", "abaa", "abaa", "abaa", ".aa."),
        new Theme("Ender", 0x153A3C, 0x7FFFD8, 0x3BD9A8, 0xD5B3FF, 0, true, "a..a", ".bb.", ".bb.", "a..a")
    };
    private static final int[] FIRE = {0xFF5B6E, 0xFFD24A, 0x7CE0FF, 0xC58BFF, 0x7DFF9A};

    private Themes() {}

    public static String[] names() { String[] n = new String[ALL.length]; for (int i = 0; i < n.length; i++) n[i] = ALL[i].name(); return n; }
    public static Theme now() { return ALL[StyleDefs.get("theme")]; }

    /** Kleine Zeile unter dem Titel, zum Jahreswechsel mit Gruß. */
    public static String line() {
        LocalDate d = LocalDate.now();
        if (d.getMonthValue() == 12 && d.getDayOfMonth() >= 27) return "Guten Rutsch!";
        if (d.getMonthValue() == 1 && d.getDayOfMonth() <= 6) return "Frohes neues Jahr " + d.getYear() + "!";
        return "Klick: weiter, Rechtsklick: zurück";
    }

    public static void draw(Px c, Theme t, int w, int h) {
        double s = System.currentTimeMillis() % 3_600_000L / 1000d;
        if (t.art().length == 0) { fireworks(c, s, w, h); return; }
        int n = Math.max(24, w * h / 5200);
        for (int i = 0; i < n; i++) {
            Random r = new Random(i * 7919L + 13);
            double speed = 9 + r.nextDouble() * 16, len = h + 24, x0 = r.nextDouble() * w, sway = 4 + r.nextDouble() * 10, f = 0.5 + r.nextDouble();
            double p = (r.nextDouble() * len + s * speed) % len - 12, y = t.up() ? h - p : p, x = x0 + Math.sin(s * f + i) * sway;
            art(c, t, (int) x, (int) y, 110 + r.nextInt(120), i % 5 == 0 ? 2 : 1);
        }
    }

    public static void art(Px c, Theme t, int x, int y, int alpha, int size) {
        for (int j = 0; j < t.art().length; j++) {
            String row = t.art()[j];
            for (int i = 0; i < row.length(); i++) {
                char k = row.charAt(i);
                if (k == '.') continue;
                c.fill(x + i * size, y + j * size, x + (i + 1) * size, y + (j + 1) * size, alpha << 24 | (k == 'a' ? t.a() : t.b()));
            }
        }
    }

    private static void fireworks(Px c, double s, int w, int h) {
        c.fill(0, 0, w, h, 0x55060818);
        for (int k = 0; k < 6; k++) {
            double d = 2.6, q = s / d + k / 6d; long run = (long) q; double t = q - run;
            Random r = new Random(run * 31 + k * 977);
            double x = w * (0.08 + 0.84 * r.nextDouble()), y = h * (0.1 + 0.45 * r.nextDouble()); int col = FIRE[r.nextInt(FIRE.length)];
            if (t < 0.3) { // Rakete steigt auf
                double u = t / 0.3; int yy = (int) (h + (y - h) * (1 - (1 - u) * (1 - u)));
                for (int i = 0; i < 5; i++) c.fill((int) x, yy + i * 3, (int) x + 2, yy + i * 3 + 2, (220 - i * 42) << 24 | 0xFFE9B0);
                continue;
            }
            double u = (t - 0.3) / 0.7, e = 1 - Math.pow(1 - u, 3); int alpha = (int) (235 * (1 - u) * (1 - u) + 5), rays = 22;
            for (int ring = 1; ring <= 3; ring++) for (int i = 0; i < rays; i++) {
                double a = i * Math.PI * 2 / rays + ring * 0.14, rad = e * (13 + 13 * ring);
                int px = (int) (x + Math.cos(a) * rad), py = (int) (y + Math.sin(a) * rad + u * u * 14);
                c.fill(px, py, px + (ring == 3 ? 2 : 1), py + (ring == 3 ? 2 : 1), alpha << 24 | (ring == 2 ? 0xFFFFFF : col));
            }
        }
    }
}
