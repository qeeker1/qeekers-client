package net.qeekers.client.ui;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.ingame.InventoryScreen;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.qeekers.client.CapeManager;
import net.qeekers.client.QeekersConfig;
import net.qeekers.client.cosmetics.CosmeticDefs;
import net.qeekers.client.cosmetics.CosmeticsManager;
import net.qeekers.client.emotes.EmoteDefs;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.sky.Skies;
import net.qeekers.client.styles.Sorter;
import net.qeekers.client.styles.StyleDefs;
import net.minecraft.item.ItemStack;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Menü im Spiel (rechte Shift-Taste): Himmel, Cosmetics, Emotes, Anzeige. */
public class QeekersMenuScreen extends Screen {
    private static final String[] TABS = {"Himmel", "Cosmetics", "Emotes", "Sortieren", "Anzeige"};
    private static int tab = 0; // merkt sich die zuletzt offene Seite

    private record Hit(int x, int y, int w, int h, Runnable run) {}

    private final Screen parent;
    private final List<Hit> hits = new ArrayList<>();
    private int px, py, pw, ph, scroll = 0, maxScroll = 0;
    private int mx, my;

    public QeekersMenuScreen(Screen parent) { super(Text.literal("Qeekers-Menü")); this.parent = parent; }

    @Override
    public boolean shouldPause() { return false; }

    @Override
    protected void init() {
        pw = Math.min(420, width - 16);
        ph = Math.min(250, height - 16);
        px = (width - pw) / 2;
        py = (height - ph) / 2;
        scroll = 0;
    }

    @Override
    public void close() { QeekersConfig.save(); client.setScreen(parent); }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        mx = mouseX; my = mouseY;
        hits.clear();
        QeekersConfig cfg = QeekersConfig.get();
        if (client.world == null) {
            ctx.fill(0, 0, width, height, 0xFF08080C);
            Skies.Sky s = Skies.byId(cfg.menuSky);
            if (s != null) Ui.skyMoving(ctx, s, width, height, mouseX / (float) width - 0.5f);
        }
        ctx.fill(0, 0, width, height, 0x66000000);
        Ui.box(ctx, px, py, pw, ph, 0xE0101116);
        Ui.frame(ctx, px, py, pw, ph, 0x38FFFFFF);

        ctx.drawTexture(Ui.LOGO, px + 10, py + 8, 18, 18, 0, 0, 128, 128, 128, 128);
        if (pw >= 370) ctx.drawTextWithShadow(textRenderer, "Qeekers", px + 32, py + 13, Ui.WHITE);
        int tx = px + (pw < 370 ? 32 : 82), tw = Math.min(78, (px + pw - 10 - tx) / TABS.length - 4);
        for (int i = 0; i < TABS.length; i++) {
            int k = i;
            button(ctx, tx + i * (tw + 4), py + 8, tw, 18, TABS[i], tab == i, () -> { tab = k; scroll = 0; });
        }

        int cx = px + 10, cy = py + 36, cw = pw - 20, ch = ph - 60;
        switch (tab) {
            case 0 -> skies(ctx, cfg, cx, cy, cw, ch);
            case 1 -> cosmetics(ctx, cfg, cx, cy, cw, ch);
            case 2 -> emotes(ctx, cx, cy, cw, ch);
            case 3 -> sorting(ctx, cfg, cx, cy, cw, ch);
            default -> display(ctx, cfg, cx, cy, cw);
        }
        String hint = switch (tab) {
            case 0 -> client.world == null ? "Hier wählst du den Hintergrund vom Startbildschirm." : "Klick auf einen Himmel. Nur du siehst ihn.";
            case 1 -> "Neue Sachen anziehen: im Launcher, danach hier auf Neu laden.";
            case 2 -> client.world == null ? "Geht nur in einer Welt." : "Klick spielt das Emote ab. Schnell: Taste B halten.";
            case 3 -> "Auf fremden Servern kann Sortieren verboten sein. Dann hier auf Aus stellen.";
            default -> "Klick schaltet um. Esc schließt das Menü.";
        };
        ctx.drawText(textRenderer, hint, px + 12, py + ph - 15, Ui.GREY, false);
    }

    private void button(DrawContext c, int x, int y, int w, int h, String label, boolean strong, Runnable run) {
        Ui.button(c, textRenderer, x, y, w, h, label, Ui.in(mx, my, x, y, w, h), strong);
        hits.add(new Hit(x, y, w, h, run));
    }

    private void skies(DrawContext c, QeekersConfig cfg, int x, int y, int w, int h) {
        boolean title = client.world == null;
        String cur = title ? cfg.menuSky : cfg.sky;
        int cols = 3, gap = 6, bw = (w - gap * (cols - 1)) / cols, bh = (h - gap * 2) / 3;
        for (int i = 0; i <= Skies.all().size(); i++) {
            Skies.Sky s = i == 0 ? null : Skies.all().get(i - 1);
            String id = s == null ? "" : s.id();
            int bx = x + (i % cols) * (bw + gap), by = y + (i / cols) * (bh + gap);
            boolean on = cur.equals(id), hover = Ui.in(mx, my, bx, by, bw, bh);
            if (s == null) Ui.box(c, bx, by, bw, bh, 0xFF22242C); else Ui.sky(c, s, bx, by, bw, bh, 0f);
            c.fill(bx, by + bh - 14, bx + bw, by + bh, 0xA6000000);
            c.drawTextWithShadow(textRenderer, s == null ? (title ? "Schwarz" : "Minecraft") : s.name(), bx + 5, by + bh - 11, on ? Ui.YELLOW : Ui.WHITE);
            c.drawBorder(bx - 1, by - 1, bw + 2, bh + 2, on ? Ui.YELLOW : hover ? 0xFFFFFFFF : 0x38FFFFFF);
            hits.add(new Hit(bx, by, bw, bh, () -> { if (title) cfg.menuSky = id; else cfg.sky = id; QeekersConfig.save(); }));
        }
    }

    private int toggle(DrawContext c, int x, int y, int w, String label, boolean on, Runnable run) {
        boolean hover = Ui.in(mx, my, x, y, w, 18);
        Ui.box(c, x, y, w, 18, hover ? 0xFF2C2F3A : 0xFF1C1E26);
        c.drawText(textRenderer, textRenderer.trimToWidth(label, w - 44), x + 7, y + 5, on ? Ui.WHITE : Ui.GREY, false);
        Ui.box(c, x + w - 30, y + 4, 22, 10, on ? Ui.YELLOW : 0xFF4A4D5A);
        Ui.box(c, on ? x + w - 18 : x + w - 29, y + 5, 9, 8, on ? 0xFF101014 : 0xFFD0D2DC);
        hits.add(new Hit(x, y, w, 18, () -> { run.run(); QeekersConfig.save(); }));
        return y + 21;
    }

    private void cosmetics(DrawContext c, QeekersConfig cfg, int x, int y, int w, int h) {
        int left = Math.min(120, w / 3), rx = x + left + 8, rw = w - left - 8;
        Ui.box(c, x, y, left, h, 0xFF1C1E26);
        if (client.player != null) InventoryScreen.drawEntity(c, x + 2, y + 2, x + left - 2, y + h - 2, Math.min(h / 3, 52), 0.0625f, mx, my, client.player);
        else c.drawCenteredTextWithShadow(textRenderer, "Nur in einer Welt", x + left / 2, y + h / 2 - 4, Ui.GREY);

        int half = (rw - 4) / 2;
        toggle(c, rx, y, half, "Meine zeigen", cfg.ownCosmetics, () -> cfg.ownCosmetics = !cfg.ownCosmetics);
        toggle(c, rx + half + 4, y, half, "Andere zeigen", cfg.otherCosmetics, () -> cfg.otherCosmetics = !cfg.otherCosmetics);
        toggle(c, rx, y + 21, half, "Capes zeigen", cfg.capes, () -> cfg.capes = !cfg.capes);
        UUID me = client.getSession().getUuidOrNull();
        button(c, rx + half + 4, y + 21, half, 18, "Neu laden", false, () -> { if (me != null) { CosmeticsManager.refresh(me); CapeManager.refresh(me); } });

        int ly = y + 46;
        List<String> worn = me == null ? List.of() : CosmeticsManager.get(me);
        c.drawText(textRenderer, worn.isEmpty() ? "Du hast gerade nichts angelegt." : "Angelegt (Klick blendet bei dir aus):", rx, ly, Ui.GREY, false);
        int top = ly + 12, bottom = y + h, rows = (worn.size() + 1) / 2;
        maxScroll = Math.max(0, rows * 21 - (bottom - top));
        scroll = Math.min(scroll, maxScroll);
        for (int i = 0; i < worn.size(); i++) {
            int iy = top + (i / 2) * 21 - scroll;
            if (iy < top || iy + 18 > bottom) continue;
            String id = worn.get(i);
            toggle(c, rx + (i % 2) * (half + 4), iy, half, CosmeticDefs.name(id), !cfg.hidden.contains(id),
                    () -> { if (!cfg.hidden.remove(id)) cfg.hidden.add(id); });
        }
    }

    private void emotes(DrawContext c, int x, int y, int w, int h) {
        List<EmoteDefs.Emote> all = EmoteDefs.all();
        int cols = 4, gap = 4, bw = (w - gap * (cols - 1)) / cols, bh = 20, rows = (all.size() + cols - 1) / cols;
        maxScroll = Math.max(0, rows * (bh + gap) - h);
        scroll = Math.min(scroll, maxScroll);
        for (int i = 0; i < all.size(); i++) {
            EmoteDefs.Emote e = all.get(i);
            int by = y + (i / cols) * (bh + gap) - scroll;
            if (by < y || by + bh > y + h) continue;
            button(c, x + (i % cols) * (bw + gap), by, bw, bh, textRenderer.trimToWidth(e.name(), bw - 6), false, () -> {
                if (client.player == null) return;
                client.setScreen(null);
                EmoteManager.playLocal(e.id());
            });
        }
    }

    /** Sortieren: Art auswählen, darunter ein Beispiel, das sofort umspringt. */
    private void sorting(DrawContext c, QeekersConfig cfg, int x, int y, int w, int h) {
        String[] names = StyleDefs.SORT.values(); int bw = (w - 12) / names.length, now = StyleDefs.get("sort");
        for (int i = 0; i < names.length; i++) { int k = i; button(c, x + i * (bw + 4), y, bw, 18, names[i], now == i, () -> { cfg.styles.put("sort", k); QeekersConfig.save(); }); }
        y += 26;
        if (client.world != null) {
            Ui.box(c, x, y, w, 56, 0xFF1C1E26);
            c.drawText(textRenderer, "Vorher", x + 8, y + 10, Ui.GREY, false);
            c.drawText(textRenderer, now == 0 ? "Aus" : "Nachher", x + 8, y + 37, now == 0 ? Ui.GREY : Ui.YELLOW, false);
            for (int row = 0; row < 2; row++) {
                List<ItemStack> l = Sorter.sample(row == 1);
                for (int i = 0; i < l.size() && 58 + i * 20 + 18 < w; i++) {
                    int ix = x + 58 + i * 20, iy = y + 6 + row * 27;
                    Ui.box(c, ix, iy, 18, 18, 0xFF2C2F3A); c.drawItem(l.get(i), ix + 1, iy + 1);
                }
            }
            y += 64;
        }
        String[] help = now == 0 ? new String[]{"Sortieren ist aus. Wähle oben aus, wie sortiert werden soll."}
            : new String[]{"Inventar offen:  R drücken", "Kiste offen:  R sortiert die Kiste, Shift + R dein Inventar", "Deine Leiste und deine Rüstung bleiben, wie sie sind."};
        for (String s : help) { c.drawText(textRenderer, s, x + 2, y, Ui.WHITE, false); y += 13; }
    }

    private void display(DrawContext c, QeekersConfig cfg, int x, int y, int w) {
        if (client.world != null) { button(c, x, y, w, 17, "Qeekers Styles öffnen (2x linke Shift-Taste)", true, () -> { QeekersConfig.save(); client.setScreen(new StylesScreen(null)); }); y += 21; }
        y = toggle(c, x, y, w, "FPS anzeigen", cfg.hudFps, () -> cfg.hudFps = !cfg.hudFps);
        y = toggle(c, x, y, w, "Ping anzeigen", cfg.hudPing, () -> cfg.hudPing = !cfg.hudPing);
        y = toggle(c, x, y, w, "Koordinaten anzeigen", cfg.hudCoords, () -> cfg.hudCoords = !cfg.hudCoords);
        y = toggle(c, x, y, w, "Uhrzeit anzeigen", cfg.hudClock, () -> cfg.hudClock = !cfg.hudClock);
        y = toggle(c, x, y, w, "Mehr FPS (Cosmetics einfacher)", cfg.fast, () -> cfg.fast = !cfg.fast);
        y = toggle(c, x, y, w, "Hintergrund im Hauptmenü bewegt sich", cfg.menuMove, () -> cfg.menuMove = !cfg.menuMove);
        toggle(c, x, y, w, "Qeekers-Startbildschirm", cfg.titleScreen, () -> cfg.titleScreen = !cfg.titleScreen);
    }

    @Override
    public boolean mouseClicked(double x, double y, int button) {
        if (button == 0) for (Hit h : List.copyOf(hits)) if (Ui.in(x, y, h.x, h.y, h.w, h.h)) {
            client.getSoundManager().play(PositionedSoundInstance.master(SoundEvents.UI_BUTTON_CLICK, 1f));
            h.run.run();
            return true;
        }
        return false;
    }

    @Override
    public boolean mouseScrolled(double x, double y, double horizontal, double vertical) {
        scroll = Math.max(0, Math.min(maxScroll, scroll - (int) (vertical * 21)));
        return true;
    }

    @Override
    public boolean keyPressed(int key, int scan, int mods) {
        if (key == GLFW.GLFW_KEY_RIGHT_SHIFT) { close(); return true; }
        return super.keyPressed(key, scan, mods);
    }
}
