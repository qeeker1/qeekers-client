package net.qeekers.client.ui;

import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.util.Identifier;
import net.qeekers.client.sky.Skies;

/** Zeichenhilfen: abgerundete Kästen, Knöpfe, Himmel als Bild. */
public final class Ui {
    public static final int YELLOW = 0xFFFFD228, WHITE = 0xFFFFFFFF, GREY = 0xFFB4B6C2;
    public static final Identifier LOGO = new Identifier("qeekers", "textures/gui/logo.png");

    private Ui() {}

    public static boolean in(double mx, double my, int x, int y, int w, int h) { return mx >= x && mx < x + w && my >= y && my < y + h; }

    /** Gefüllter Kasten mit runden Ecken (2 Pixel). */
    public static void box(DrawContext c, int x, int y, int w, int h, int col) {
        c.fill(x + 2, y, x + w - 2, y + 1, col);
        c.fill(x + 1, y + 1, x + w - 1, y + 2, col);
        c.fill(x, y + 2, x + w, y + h - 2, col);
        c.fill(x + 1, y + h - 2, x + w - 1, y + h - 1, col);
        c.fill(x + 2, y + h - 1, x + w - 2, y + h, col);
    }

    public static void frame(DrawContext c, int x, int y, int w, int h, int col) {
        c.fill(x + 2, y, x + w - 2, y + 1, col);
        c.fill(x + 2, y + h - 1, x + w - 2, y + h, col);
        c.fill(x, y + 2, x + 1, y + h - 2, col);
        c.fill(x + w - 1, y + 2, x + w, y + h - 2, col);
        c.fill(x + 1, y + 1, x + 2, y + 2, col);
        c.fill(x + w - 2, y + 1, x + w - 1, y + 2, col);
        c.fill(x + 1, y + h - 2, x + 2, y + h - 1, col);
        c.fill(x + w - 2, y + h - 2, x + w - 1, y + h - 1, col);
    }

    public static void button(DrawContext c, TextRenderer t, int x, int y, int w, int h, String label, boolean hover, boolean strong) {
        box(c, x, y, w, h, strong ? (hover ? 0xFFFFE27A : YELLOW) : hover ? 0xE6FFFFFF : 0xB3121318);
        if (!strong) frame(c, x, y, w, h, hover ? 0xFFFFFFFF : 0x40FFFFFF);
        boolean dark = strong || hover;
        c.drawText(t, label, x + (w - t.getWidth(label)) / 2, y + (h - 8) / 2, dark ? 0xFF101014 : WHITE, !dark);
    }

    /** Ausschnitt der Vorderseite eines Himmels, füllt das Rechteck ohne Verzerrung. */
    public static void sky(DrawContext c, Skies.Sky s, int x, int y, int w, int h, float pan) {
        int rw, rh;
        if (w * 1f / h > 512f / 420f) { rw = 512; rh = Math.max(1, Math.round(512f * h / w)); }
        else { rh = 420; rw = Math.max(1, Math.round(420f * w / h)); }
        float u = (512 - rw) / 2f * (1 + pan), v = Math.max(0, Math.min(290 - rh, 60));
        c.drawTexture(s.texture(), x, y, w, h, u, Math.max(0, v), rw, rh, 1536, 1024);
    }
}
