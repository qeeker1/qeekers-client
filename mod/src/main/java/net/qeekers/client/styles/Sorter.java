package net.qeekers.client.styles;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.Element;
import net.minecraft.client.gui.ParentElement;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.ingame.GenericContainerScreen;
import net.minecraft.client.gui.screen.ingame.InventoryScreen;
import net.minecraft.client.gui.screen.ingame.ShulkerBoxScreen;
import net.minecraft.client.gui.screen.recipebook.RecipeBookWidget;
import net.minecraft.client.gui.widget.TextFieldWidget;
import net.minecraft.client.util.InputUtil;
import net.minecraft.item.BlockItem;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.slot.SlotActionType;
import net.qeekers.client.ui.Ui;
import org.lwjgl.glfw.GLFW;

import java.util.ArrayList;
import java.util.List;

/** Sortiert Kiste oder Inventar mit der Taste R. Macht dieselben Klicks wie ein Spieler, Leiste und Rüstung bleiben, wie sie sind. */
public final class Sorter {
    private static boolean down;
    private static List<Integer> slots;
    private static int id, steps;

    private Sorter() {}

    /** Nur echte Kisten und das eigene Inventar: In Server-Menüs (Shops, Auswahl) wäre jeder Klick eine Aktion. */
    private static boolean chest(Screen s) { return (s instanceof GenericContainerScreen || s instanceof ShulkerBoxScreen) && String.valueOf(s.getTitle().getContent()).contains("container."); }
    private static boolean usable(MinecraftClient mc) { return StyleDefs.get("sort") > 0 && mc.player != null && !mc.player.isSpectator() && (mc.currentScreen instanceof InventoryScreen || chest(mc.currentScreen)); }

    /** Tippt der Spieler gerade in ein Suchfeld? */
    private static boolean typing(Screen s) {
        Element f = s.getFocused();
        while (f instanceof ParentElement p && p.getFocused() != null) f = p.getFocused();
        return f instanceof TextFieldWidget || f instanceof RecipeBookWidget r && r.isOpen();
    }

    public static void tick(MinecraftClient mc) {
        if (!usable(mc)) { slots = null; down = false; return; }
        boolean key = InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_R);
        boolean shift = InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_LEFT_SHIFT) || InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_RIGHT_SHIFT);
        ScreenHandler h = mc.player.currentScreenHandler;
        if (key && !down && slots == null && !typing(mc.currentScreen) && h.getCursorStack().isEmpty()) {
            int box = h.slots.size() - 36; boolean chest = chest(mc.currentScreen);
            int from = chest ? shift ? box : 0 : 9, to = chest && !shift ? box : from + 27;
            slots = new ArrayList<>(); id = h.syncId; steps = 0;
            for (int i = from; i < to; i++) if (!String.valueOf(h.slots.get(i).getStack().getItem()).endsWith("bundle")) slots.add(i); // Bündel würden Sachen schlucken
        }
        down = key;
        if (slots == null) return;
        if (h.syncId != id || !h.getCursorStack().isEmpty()) { slots = null; return; }
        for (int n = 0; n < 2; n++) if (++steps > 200 || !step(mc, h)) { slots = null; return; }
    }

    private static ItemStack at(ScreenHandler h, int k) { return h.slots.get(slots.get(k)).getStack(); }

    /** Ein Tausch pro Aufruf: erst halbe Stapel zusammenlegen, dann den nächsten richtigen Platz füllen. false = fertig. */
    private static boolean step(MinecraftClient mc, ScreenHandler h) {
        int n = slots.size();
        for (int i = 0; i < n; i++) {
            ItemStack a = at(h, i);
            if (a.isEmpty() || a.getCount() >= a.getMaxCount()) continue;
            for (int j = i + 1; j < n; j++) if (same(a, at(h, j)) && at(h, j).getCount() < a.getMaxCount()) return move(mc, h, j, i);
        }
        for (int i = 0; i < n; i++) {
            int best = i;
            for (int j = i + 1; j < n; j++) if (order(at(h, j), at(h, best)) < 0) best = j;
            if (best != i) return move(mc, h, best, i);
        }
        return false;
    }

    private static boolean move(MinecraftClient mc, ScreenHandler h, int from, int to) {
        click(mc, h, from); click(mc, h, to);
        if (!h.getCursorStack().isEmpty()) click(mc, h, from);
        return h.getCursorStack().isEmpty();
    }

    private static void click(MinecraftClient mc, ScreenHandler h, int k) { mc.interactionManager.clickSlot(h.syncId, slots.get(k), 0, SlotActionType.PICKUP, mc.player); }

    private static boolean same(ItemStack a, ItemStack b) { return !b.isEmpty() && a.getItem() == b.getItem() && ItemStack.areEqual(a.copyWithCount(1), b.copyWithCount(1)); }

    private static int order(ItemStack a, ItemStack b) {
        if (a.isEmpty() || b.isEmpty()) return Boolean.compare(a.isEmpty(), b.isEmpty());
        int mode = StyleDefs.get("sort"), c = 0;
        if (mode <= 2) c = Boolean.compare(!(a.getItem() instanceof BlockItem), !(b.getItem() instanceof BlockItem));
        if (c == 0 && mode == 2) c = Integer.compare(color(a), color(b));
        if (c == 0 && mode == 3) c = a.getName().getString().compareToIgnoreCase(b.getName().getString());
        if (c == 0) c = Integer.compare(Registries.ITEM.getRawId(a.getItem()), Registries.ITEM.getRawId(b.getItem()));
        return c != 0 ? c : Integer.compare(b.getCount(), a.getCount());
    }

    /** Beispiel fürs Menü: dieselben Sachen durcheinander oder so, wie gerade sortiert wird. */
    public static List<ItemStack> sample(boolean sorted) {
        List<ItemStack> l = new ArrayList<>();
        for (net.minecraft.item.Item i : new net.minecraft.item.Item[]{Items.RED_WOOL, Items.DIAMOND, Items.STONE, Items.BLUE_WOOL, Items.APPLE, Items.OAK_PLANKS, Items.LIME_WOOL, Items.IRON_PICKAXE, Items.COBBLESTONE, Items.YELLOW_WOOL, Items.STICK, Items.DIRT, Items.WHITE_WOOL, Items.BREAD}) l.add(new ItemStack(i));
        if (sorted && StyleDefs.get("sort") > 0) l.sort(Sorter::order);
        return l;
    }

    private static int color(ItemStack s) { return s.getItem() instanceof BlockItem b ? StyleDefs.hue(b.getBlock().getDefaultMapColor().color) : 0; }

    /** Kleiner Hinweis über dem Fenster. gx, gy = linke obere Ecke vom Inventar. */
    public static void label(DrawContext ctx, int gx, int gy) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (!usable(mc)) return;
        boolean chest = chest(mc.currentScreen); int all = mc.player.currentScreenHandler.slots.size();
        String t = chest ? "R: Kiste sortieren    Shift+R: Inventar" : "R: Sortieren";
        int w = mc.textRenderer.getWidth(t) + 10, top = (mc.currentScreen.height - (chest ? 78 + all / 9 * 18 - 36 : 166)) / 2;
        int x = gx + (176 - w) / 2, y = gy - Math.min(16, Math.max(0, top - 1));
        Ui.box(ctx, x, y, w, 13, 0xF0F4F5F8);
        ctx.drawText(mc.textRenderer, t, x + 5, y + 3, 0xFF14151B, false);
    }
}
