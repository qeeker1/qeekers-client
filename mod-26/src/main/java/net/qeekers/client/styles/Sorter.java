package net.qeekers.client.styles;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.events.GuiEventListener;
import net.minecraft.client.gui.components.events.ContainerEventHandler;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.ContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.gui.screens.inventory.ShulkerBoxScreen;
import net.minecraft.client.gui.screens.recipebook.RecipeBookComponent;
import net.minecraft.client.gui.components.EditBox;
import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.qeekers.client.Mc;
import net.qeekers.client.ui.Ui;

import java.util.ArrayList;
import java.util.List;

/** Sortiert Kiste oder Inventar mit der Taste R. Macht dieselben Klicks wie ein Spieler, Leiste und Rüstung bleiben, wie sie sind. */
public final class Sorter {
    private static boolean down;
    private static List<Integer> slots;
    private static int id, steps;

    private Sorter() {}

    /** Nur echte Kisten und das eigene Inventar: In Server-Menüs (Shops, Auswahl) wäre jeder Klick eine Aktion. */
    private static boolean chest(Screen s) { return (s instanceof ContainerScreen || s instanceof ShulkerBoxScreen) && String.valueOf(s.getTitle().getContents()).contains("container."); }
    private static boolean usable(Minecraft mc) { return StyleDefs.get("sort") > 0 && mc.player != null && !mc.player.isSpectator() && (Mc.screen() instanceof InventoryScreen || chest(Mc.screen())); }

    /** Tippt der Spieler gerade in ein Suchfeld? */
    private static boolean typing(Screen s) {
        GuiEventListener f = s.getFocused();
        while (f instanceof ContainerEventHandler p && p.getFocused() != null) f = p.getFocused();
        return f instanceof EditBox || f instanceof RecipeBookComponent<?> r && r.isVisible();
    }

    public static void tick(Minecraft mc) {
        if (!usable(mc)) { slots = null; down = false; return; }
        boolean key = Mc.key(InputConstants.KEY_R);
        boolean shift = Mc.key(InputConstants.KEY_LSHIFT) || Mc.key(InputConstants.KEY_RSHIFT);
        AbstractContainerMenu h = mc.player.containerMenu;
        if (key && !down && slots == null && !typing(Mc.screen()) && h.getCarried().isEmpty()) {
            int box = h.slots.size() - 36; boolean chest = chest(Mc.screen());
            int from = chest ? shift ? box : 0 : 9, to = chest && !shift ? box : from + 27;
            slots = new ArrayList<>(); id = h.containerId; steps = 0;
            for (int i = from; i < to; i++) if (!String.valueOf(h.slots.get(i).getItem().getItem()).endsWith("bundle")) slots.add(i); // Bündel würden Sachen schlucken
        }
        down = key;
        if (slots == null) return;
        if (h.containerId != id || !h.getCarried().isEmpty()) { slots = null; return; }
        for (int n = 0; n < 2; n++) if (++steps > 200 || !step(mc, h)) { slots = null; return; }
    }

    private static ItemStack at(AbstractContainerMenu h, int k) { return h.slots.get(slots.get(k)).getItem(); }

    /** Ein Tausch pro Aufruf: erst halbe Stapel zusammenlegen, dann den nächsten richtigen Platz füllen. false = fertig. */
    private static boolean step(Minecraft mc, AbstractContainerMenu h) {
        int n = slots.size();
        for (int i = 0; i < n; i++) {
            ItemStack a = at(h, i);
            if (a.isEmpty() || a.getCount() >= a.getMaxStackSize()) continue;
            for (int j = i + 1; j < n; j++) if (same(a, at(h, j)) && at(h, j).getCount() < a.getMaxStackSize()) return move(mc, h, j, i);
        }
        for (int i = 0; i < n; i++) {
            int best = i;
            for (int j = i + 1; j < n; j++) if (order(at(h, j), at(h, best)) < 0) best = j;
            if (best != i) return move(mc, h, best, i);
        }
        return false;
    }

    private static boolean move(Minecraft mc, AbstractContainerMenu h, int from, int to) {
        click(mc, h, from); click(mc, h, to);
        if (!h.getCarried().isEmpty()) click(mc, h, from);
        return h.getCarried().isEmpty();
    }

    private static void click(Minecraft mc, AbstractContainerMenu h, int k) { mc.gameMode.handleContainerInput(h.containerId, slots.get(k), 0, ContainerInput.PICKUP, mc.player); }

    private static boolean same(ItemStack a, ItemStack b) { return !b.isEmpty() && a.getItem() == b.getItem() && ItemStack.matches(a.copyWithCount(1), b.copyWithCount(1)); }

    private static int order(ItemStack a, ItemStack b) {
        if (a.isEmpty() || b.isEmpty()) return Boolean.compare(a.isEmpty(), b.isEmpty());
        int mode = StyleDefs.get("sort"), c = 0;
        if (mode <= 2) c = Boolean.compare(!(a.getItem() instanceof BlockItem), !(b.getItem() instanceof BlockItem));
        if (c == 0 && mode == 2) c = Integer.compare(color(a), color(b));
        if (c == 0 && mode == 3) c = a.getHoverName().getString().compareToIgnoreCase(b.getHoverName().getString());
        if (c == 0) c = Integer.compare(BuiltInRegistries.ITEM.getId(a.getItem()), BuiltInRegistries.ITEM.getId(b.getItem()));
        return c != 0 ? c : Integer.compare(b.getCount(), a.getCount());
    }

    /** Beispiel fürs Menü: dieselben Sachen durcheinander oder so, wie gerade sortiert wird. */
    public static List<ItemStack> sample(boolean sorted) {
        List<ItemStack> l = new ArrayList<>();
        for (net.minecraft.world.item.Item i : new net.minecraft.world.item.Item[]{Items.RED_WOOL, Items.DIAMOND, Items.STONE, Items.BLUE_WOOL, Items.APPLE, Items.OAK_PLANKS, Items.LIME_WOOL, Items.IRON_PICKAXE, Items.COBBLESTONE, Items.YELLOW_WOOL, Items.STICK, Items.DIRT, Items.WHITE_WOOL, Items.BREAD}) l.add(new ItemStack(i));
        if (sorted && StyleDefs.get("sort") > 0) l.sort(Sorter::order);
        return l;
    }

    private static int color(ItemStack s) { return s.getItem() instanceof BlockItem b ? StyleDefs.hue(b.getBlock().defaultMapColor().col) : 0; }

    /** Kleiner Hinweis über dem Fenster. gx, gy = linke obere Ecke vom Inventar. */
    public static void label(GuiGraphicsExtractor ctx, int gx, int gy) {
        Minecraft mc = Minecraft.getInstance();
        if (!usable(mc)) return;
        boolean chest = chest(Mc.screen()); int all = mc.player.containerMenu.slots.size();
        String t = chest ? "R: Kiste sortieren    Shift+R: Inventar" : "R: Sortieren";
        int w = mc.font.width(t) + 10, top = (Mc.screen().height - (chest ? 78 + all / 9 * 18 - 36 : 166)) / 2;
        int x = gx + (176 - w) / 2, y = gy - Math.min(16, Math.max(0, top - 1));
        Ui.box(ctx, x, y, w, 13, 0xF0F4F5F8);
        ctx.text(mc.font, t, x + 5, y + 3, 0xFF14151B, false);
    }
}
