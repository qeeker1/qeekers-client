package net.qeekers.client.ui;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.util.InputUtil;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import net.qeekers.client.QeekersConfig;
import net.qeekers.client.styles.StyleDefs;
import net.qeekers.client.styles.Styles;
import net.qeekers.client.styles.Themes;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Qeekers Styles: Kacheln für Effekte und Anzeigen. Öffnet mit zweimal links Shift. */
public class StylesScreen extends Screen {
    private static final int GAP = 6, CARD = 62;
    private final Screen parent;
    private final Map<String, ItemStack> icons = new java.util.HashMap<>();
    private final List<StyleDefs.Opt> opts = new ArrayList<>();
    private int cols, cw, x0, y0, viewH, scroll, maxScroll;
    private boolean armed;

    public StylesScreen(Screen parent) {
        super(Text.literal("Qeekers Styles")); this.parent = parent;
        icon("sort", Items.CHEST); icon("crystal", Items.END_CRYSTAL); icon("totem", Items.TOTEM_OF_UNDYING); icon("drop", Items.SHIELD); icon("loot", Items.GOLD_INGOT); icon("kill", Items.NETHERITE_SWORD);
        icon("mace", Registries.ITEM.get(new Identifier("mace"))); icon("hit", Items.BLAZE_POWDER); icon("hitcolor", Items.REDSTONE); icon("blast", Items.NETHERITE_LEGGINGS);
        icon("armor", Items.DIAMOND_CHESTPLATE); icon("zoom", Items.SPYGLASS); icon("theme", Items.PAINTING);
        for (StyleDefs.Opt o : StyleDefs.ALL) if (!icons.get(o.key()).isEmpty()) opts.add(o); // alte Versionen kennen keine Mace
    }

    private void icon(String key, Item item) { icons.put(key, new ItemStack(item)); }

    @Override
    public boolean shouldPause() { return false; }

    @Override
    protected void init() {
        cols = width >= 400 ? 4 : 3;
        cw = Math.min(104, (width - 24 - GAP * (cols - 1)) / cols);
        x0 = (width - total()) / 2;
        int rows = (opts.size() + cols - 1) / cols, all = rows * (CARD + GAP) - GAP;
        viewH = Math.min(all, height - 78);
        y0 = Math.max(46, (height - viewH - 78) / 2 + 46);
        maxScroll = Math.max(0, all - viewH);
        scroll = Math.min(scroll, maxScroll);
    }

    private int total() { return cols * cw + (cols - 1) * GAP; }

    @Override
    public void close() { QeekersConfig.save(); client.setScreen(parent); }

    @Override
    public void tick() { // nochmal links Shift schließt, aber erst nach dem Loslassen
        boolean down = InputUtil.isKeyPressed(client.getWindow().getHandle(), GLFW.GLFW_KEY_LEFT_SHIFT);
        if (!down) armed = true; else if (armed) close();
    }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        Themes.Theme t = Themes.now(); boolean bright = t.bright();
        int accent = 0xFF000000 | t.accent(), mark = bright ? 0xFF14151B : accent, w = total();
        ctx.fillGradient(0, 0, width, height, bright ? 0x40000000 : 0x44000000 | t.main(), 0x99000000);
        Themes.draw(ctx::fill, t, width, height);
        // Kopf: Logo, Titel, Farbpunkte zum direkten Wechseln
        ctx.drawTexture(Ui.LOGO, x0, y0 - 34, 24, 24, 0, 0, 128, 128, 128, 128);
        ctx.drawTextWithShadow(textRenderer, "Qeekers Styles", x0 + 30, y0 - 32, 0xFFFFFFFF);
        ctx.drawTextWithShadow(textRenderer, Themes.line(), x0 + 30, y0 - 20, accent);
        String hint = "";
        for (int i = 0; i < Themes.ALL.length; i++) {
            int dx = dotX(i), dy = y0 - 24; boolean on = Themes.ALL[i] == t, hover = Ui.in(mouseX, mouseY, dx - 1, dy - 3, 10, 14);
            ctx.fill(dx, dy, dx + 8, dy + 8, 0xFF000000 | Themes.ALL[i].accent());
            if (on || hover) Ui.frame(ctx, dx - 2, dy - 2, 12, 12, 0xFFFFFFFF);
            if (hover) hint = "Design: " + Themes.ALL[i].name();
        }
        ctx.enableScissor(x0 - 2, y0 - 1, x0 + w + 2, y0 + viewH + 1);
        for (int i = 0; i < opts.size(); i++) {
            StyleDefs.Opt o = opts.get(i); int x = x0 + i % cols * (cw + GAP), y = y0 + i / cols * (CARD + GAP) - scroll;
            if (y + CARD < y0 || y > y0 + viewH) continue;
            boolean hover = mouseY >= y0 && mouseY < y0 + viewH && Ui.in(mouseX, mouseY, x, y, cw, CARD); int v = StyleDefs.get(o.key());
            boolean on = v > 0 && !o.key().equals("theme");
            Ui.box(ctx, x, y, cw, CARD, (bright ? hover ? 0xFF000000 : 0xDE000000 : hover ? 0xE6000000 : 0xB8000000) | (hover ? light(t.main()) : t.main()));
            Ui.frame(ctx, x, y, cw, CARD, on ? mark : bright ? 0xFFFFFFFF : 0x30FFFFFF);
            int ix = x + cw / 2 - 16, iy = y + 5;
            if (o.key().equals("theme") && t.art().length > 0) {
                if (bright) Ui.box(ctx, x + cw / 2 - 17, y + 4, 34, 34, 0xFF14151B);
                Themes.art(ctx::fill, t, x + cw / 2 - t.art()[0].length() * 2, y + 21 - t.art().length * 2, 255, 4);
            }
            else {
                ctx.getMatrices().push(); ctx.getMatrices().translate(ix, iy, 0); ctx.getMatrices().scale(2f, 2f, 1f);
                ctx.drawItem(icons.get(o.key()), 0, 0);
                ctx.getMatrices().pop();
            }
            text(ctx, o.name(), x + cw / 2, y + 39, bright ? 0xFF14151B : 0xFFFFFFFF, !bright);
            text(ctx, o.values()[v], x + cw / 2, y + 50, on ? mark : bright ? 0xFF767A8A : 0xFFC9CBD6, !bright);
            if (hover) hint = o.hint();
        }
        ctx.disableScissor();
        if (maxScroll > 0) {
            int bh = Math.max(16, viewH * viewH / (viewH + maxScroll));
            ctx.fill(x0 + w + 5, y0, x0 + w + 7, y0 + viewH, 0x40FFFFFF);
            int by = y0 + (viewH - bh) * scroll / maxScroll; ctx.fill(x0 + w + 5, by, x0 + w + 7, by + bh, accent);
        }
        if (hint.isEmpty()) hint = "Schließen: Esc oder links Shift";
        int tw = textRenderer.getWidth(hint);
        Ui.box(ctx, (width - tw) / 2 - 7, y0 + viewH + 8, tw + 14, 16, bright ? 0xF0F4F5F8 : 0xCC101014);
        text(ctx, hint, width / 2, y0 + viewH + 12, bright ? 0xFF14151B : 0xFFFFFFFF, !bright);
    }

    private int dotX(int i) { return x0 + total() - (Themes.ALL.length - i) * 13 + 3; }
    private void text(DrawContext c, String s, int cx, int y, int col, boolean shadow) { c.drawText(textRenderer, s, cx - textRenderer.getWidth(s) / 2, y, col, shadow); }
    private static int light(int c) { return Math.min(255, (c >> 16 & 255) + 45) << 16 | Math.min(255, (c >> 8 & 255) + 45) << 8 | Math.min(255, (c & 255) + 45); }

    @Override
    public boolean mouseScrolled(double mouseX, double mouseY, double dx, double dy) {
        scroll = Math.max(0, Math.min(maxScroll, scroll - (int) Math.round(dy * 24)));
        return true;
    }

    @Override
    public boolean mouseClicked(double x, double y, int button) {
        boolean right = button == GLFW.GLFW_MOUSE_BUTTON_RIGHT;
        for (int i = 0; i < Themes.ALL.length; i++) if (Ui.in(x, y, dotX(i) - 1, y0 - 27, 11, 14)) { QeekersConfig.get().styles.put("theme", i); klick(); return true; }
        if (y >= y0 && y < y0 + viewH) for (int i = 0; i < opts.size(); i++) {
            if (!Ui.in(x, y, x0 + i % cols * (cw + GAP), y0 + i / cols * (CARD + GAP) - scroll, cw, CARD)) continue;
            StyleDefs.step(opts.get(i).key(), right ? -1 : 1);
            if (opts.get(i).key().equals("hitcolor")) Styles.refreshHit();
            klick();
            return true;
        }
        return false;
    }

    private void klick() { client.getSoundManager().play(PositionedSoundInstance.master(SoundEvents.UI_BUTTON_CLICK, 1f)); }
}
