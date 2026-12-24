package net.qeekers.client.ui;

import com.mojang.blaze3d.platform.InputConstants;

import net.qeekers.client.Mc;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.qeekers.client.CapeManager;
import net.qeekers.client.QeekersConfig;
import net.qeekers.client.cosmetics.CosmeticDefs;
import net.qeekers.client.cosmetics.CosmeticsManager;
import net.qeekers.client.emotes.EmoteDefs;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.sky.Skies;
import net.qeekers.client.styles.Sorter;
import net.qeekers.client.styles.StyleDefs;
import net.minecraft.world.item.ItemStack;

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

    public QeekersMenuScreen(Screen parent) { super(Component.literal("Qeekers-Menü")); this.parent = parent; }

    @Override
    public boolean isPauseScreen() { return false; }

    @Override
    protected void init() {
        pw = Math.min(420, width - 16);
        ph = Math.min(250, height - 16);
        px = (width - pw) / 2;
        py = (height - ph) / 2;
        scroll = 0;
    }

    @Override
    public void onClose() { QeekersConfig.save(); Mc.screen(parent); }

    @Override
    public void extractBackground(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {
        mx = mouseX; my = mouseY;
        hits.clear();
        QeekersConfig cfg = QeekersConfig.get();
        if (minecraft.level == null) {
            ctx.fill(0, 0, width, height, 0xFF08080C);
            Skies.Sky s = Skies.byId(cfg.menuSky);
            if (s != null) Ui.skyMoving(ctx, s, width, height, mouseX / (float) width - 0.5f);
        }
        ctx.fill(0, 0, width, height, 0x66000000);
        Ui.box(ctx, px, py, pw, ph, 0xE0101116);
        Ui.frame(ctx, px, py, pw, ph, 0x38FFFFFF);

        ctx.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, Ui.LOGO, px + 10, py + 8, 0, 0, 18, 18, 128, 128, 128, 128);
        if (pw >= 370) ctx.text(font, "Qeekers", px + 32, py + 13, Ui.WHITE);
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
            case 0 -> minecraft.level == null ? "Hier wählst du den Hintergrund vom Startbildschirm." : "Klick auf einen Himmel. Nur du siehst ihn.";
            case 1 -> "Neue Sachen anziehen: im Launcher, danach hier auf Neu laden.";
            case 2 -> minecraft.level == null ? "Geht nur in einer Welt." : "Klick spielt das Emote ab. Schnell: Taste B halten.";
            case 3 -> "Auf fremden Servern kann Sortieren verboten sein. Dann hier auf Aus stellen.";
            default -> "Klick schaltet um. Esc schließt das Menü.";
        };
        ctx.text(font, hint, px + 12, py + ph - 15, Ui.GREY, false);
    }

    private void button(GuiGraphicsExtractor c, int x, int y, int w, int h, String label, boolean strong, Runnable run) {
        Ui.button(c, font, x, y, w, h, label, Ui.in(mx, my, x, y, w, h), strong);
        hits.add(new Hit(x, y, w, h, run));
    }

    private void skies(GuiGraphicsExtractor c, QeekersConfig cfg, int x, int y, int w, int h) {
        boolean title = minecraft.level == null;
        String cur = title ? cfg.menuSky : cfg.sky;
        int cols = 3, gap = 6, bw = (w - gap * (cols - 1)) / cols, bh = (h - gap * 2) / 3;
        for (int i = 0; i <= Skies.all().size(); i++) {
            Skies.Sky s = i == 0 ? null : Skies.all().get(i - 1);
            String id = s == null ? "" : s.id();
            int bx = x + (i % cols) * (bw + gap), by = y + (i / cols) * (bh + gap);
            boolean on = cur.equals(id), hover = Ui.in(mx, my, bx, by, bw, bh);
            if (s == null) Ui.box(c, bx, by, bw, bh, 0xFF22242C); else Ui.sky(c, s, bx, by, bw, bh, 0f);
            c.fill(bx, by + bh - 14, bx + bw, by + bh, 0xA6000000);
            c.text(font, s == null ? (title ? "Schwarz" : "Minecraft") : s.name(), bx + 5, by + bh - 11, on ? Ui.YELLOW : Ui.WHITE);
            c.outline(bx - 1, by - 1, bw + 2, bh + 2, on ? Ui.YELLOW : hover ? 0xFFFFFFFF : 0x38FFFFFF);
            hits.add(new Hit(bx, by, bw, bh, () -> { if (title) cfg.menuSky = id; else cfg.sky = id; QeekersConfig.save(); }));
        }
    }

    private int toggle(GuiGraphicsExtractor c, int x, int y, int w, String label, boolean on, Runnable run) {
        boolean hover = Ui.in(mx, my, x, y, w, 18);
        Ui.box(c, x, y, w, 18, hover ? 0xFF2C2F3A : 0xFF1C1E26);
        c.text(font, font.plainSubstrByWidth(label, w - 44), x + 7, y + 5, on ? Ui.WHITE : Ui.GREY, false);
        Ui.box(c, x + w - 30, y + 4, 22, 10, on ? Ui.YELLOW : 0xFF4A4D5A);
        Ui.box(c, on ? x + w - 18 : x + w - 29, y + 5, 9, 8, on ? 0xFF101014 : 0xFFD0D2DC);
        hits.add(new Hit(x, y, w, 18, () -> { run.run(); QeekersConfig.save(); }));
        return y + 21;
    }

    private void cosmetics(GuiGraphicsExtractor c, QeekersConfig cfg, int x, int y, int w, int h) {
        int left = Math.min(120, w / 3), rx = x + left + 8, rw = w - left - 8;
        Ui.box(c, x, y, left, h, 0xFF1C1E26);
        if (minecraft.player != null) InventoryScreen.extractEntityInInventoryFollowsMouse(c, x + 2, y + 2, x + left - 2, y + h - 2, Math.min(h / 3, 52), 0.0625f, mx, my, minecraft.player);
        else c.centeredText(font, "Nur in einer Welt", x + left / 2, y + h / 2 - 4, Ui.GREY);

        int half = (rw - 4) / 2;
        toggle(c, rx, y, half, "Meine zeigen", cfg.ownCosmetics, () -> cfg.ownCosmetics = !cfg.ownCosmetics);
        toggle(c, rx + half + 4, y, half, "Andere zeigen", cfg.otherCosmetics, () -> cfg.otherCosmetics = !cfg.otherCosmetics);
        toggle(c, rx, y + 21, half, "Capes zeigen", cfg.capes, () -> cfg.capes = !cfg.capes);
        UUID me = minecraft.getUser().getProfileId();
        button(c, rx + half + 4, y + 21, half, 18, "Neu laden", false, () -> { if (me != null) { CosmeticsManager.refresh(me); CapeManager.refresh(me); } });

        int ly = y + 46;
        List<String> worn = me == null ? List.of() : CosmeticsManager.get(me);
        c.text(font, worn.isEmpty() ? "Du hast gerade nichts angelegt." : "Angelegt (Klick blendet bei dir aus):", rx, ly, Ui.GREY, false);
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

    private void emotes(GuiGraphicsExtractor c, int x, int y, int w, int h) {
        List<EmoteDefs.Emote> all = EmoteDefs.all();
        int cols = 4, gap = 4, bw = (w - gap * (cols - 1)) / cols, bh = 20, rows = (all.size() + cols - 1) / cols;
        maxScroll = Math.max(0, rows * (bh + gap) - h);
        scroll = Math.min(scroll, maxScroll);
        for (int i = 0; i < all.size(); i++) {
            EmoteDefs.Emote e = all.get(i);
            int by = y + (i / cols) * (bh + gap) - scroll;
            if (by < y || by + bh > y + h) continue;
            button(c, x + (i % cols) * (bw + gap), by, bw, bh, font.plainSubstrByWidth(e.name(), bw - 6), false, () -> {
                if (minecraft.player == null) return;
                Mc.screen(null);
                EmoteManager.playLocal(e.id());
            });
        }
    }

    /** Sortieren: Art auswählen, darunter ein Beispiel, das sofort umspringt. */
    private void sorting(GuiGraphicsExtractor c, QeekersConfig cfg, int x, int y, int w, int h) {
        String[] names = StyleDefs.SORT.values(); int bw = (w - 12) / names.length, now = StyleDefs.get("sort");
        for (int i = 0; i < names.length; i++) { int k = i; button(c, x + i * (bw + 4), y, bw, 18, names[i], now == i, () -> { cfg.styles.put("sort", k); QeekersConfig.save(); }); }
        y += 26;
        if (minecraft.level != null) {
            Ui.box(c, x, y, w, 56, 0xFF1C1E26);
            c.text(font, "Vorher", x + 8, y + 10, Ui.GREY, false);
            c.text(font, now == 0 ? "Aus" : "Nachher", x + 8, y + 37, now == 0 ? Ui.GREY : Ui.YELLOW, false);
            for (int row = 0; row < 2; row++) {
                List<ItemStack> l = Sorter.sample(row == 1);
                for (int i = 0; i < l.size() && 58 + i * 20 + 18 < w; i++) {
                    int ix = x + 58 + i * 20, iy = y + 6 + row * 27;
                    Ui.box(c, ix, iy, 18, 18, 0xFF2C2F3A); c.item(l.get(i), ix + 1, iy + 1);
                }
            }
            y += 64;
        }
        String[] help = now == 0 ? new String[]{"Sortieren ist aus. Wähle oben aus, wie sortiert werden soll."}
            : new String[]{"Inventar offen:  R drücken", "Kiste offen:  R sortiert die Kiste, Shift + R dein Inventar", "Deine Leiste und deine Rüstung bleiben, wie sie sind."};
        for (String s : help) { c.text(font, s, x + 2, y, Ui.WHITE, false); y += 13; }
    }

    private void display(GuiGraphicsExtractor c, QeekersConfig cfg, int x, int y, int w) {
        if (minecraft.level != null) { button(c, x, y, w, 17, "Qeekers Styles öffnen (2x linke Shift-Taste)", true, () -> { QeekersConfig.save(); Mc.screen(new StylesScreen(null)); }); y += 21; }
        y = toggle(c, x, y, w, "FPS anzeigen", cfg.hudFps, () -> cfg.hudFps = !cfg.hudFps);
        y = toggle(c, x, y, w, "Ping anzeigen", cfg.hudPing, () -> cfg.hudPing = !cfg.hudPing);
        y = toggle(c, x, y, w, "Koordinaten anzeigen", cfg.hudCoords, () -> cfg.hudCoords = !cfg.hudCoords);
        y = toggle(c, x, y, w, "Uhrzeit anzeigen", cfg.hudClock, () -> cfg.hudClock = !cfg.hudClock);
        y = toggle(c, x, y, w, "Mehr FPS (Cosmetics einfacher)", cfg.fast, () -> cfg.fast = !cfg.fast);
        y = toggle(c, x, y, w, "Hintergrund im Hauptmenü bewegt sich", cfg.menuMove, () -> cfg.menuMove = !cfg.menuMove);
        toggle(c, x, y, w, "Qeekers-Startbildschirm", cfg.titleScreen, () -> cfg.titleScreen = !cfg.titleScreen);
    }

    @Override
    public boolean mouseClicked(net.minecraft.client.input.MouseButtonEvent click, boolean doubled) {
        if (Ui.twice()) return true;
        double x = click.x(), y = click.y(); int button = click.button();
        if (button == InputConstants.MOUSE_BUTTON_LEFT) for (Hit h : List.copyOf(hits)) if (Ui.in(x, y, h.x, h.y, h.w, h.h)) {
            minecraft.getSoundManager().play(Mc.click());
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
    public boolean keyPressed(net.minecraft.client.input.KeyEvent input) {
        int key = input.key();
        if (key == InputConstants.KEY_RSHIFT) { onClose(); return true; }
        return super.keyPressed(input);
    }
}
