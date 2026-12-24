package net.qeekers.client.styles;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.texture.OverlayTexture;
import com.mojang.blaze3d.platform.InputConstants;
import net.qeekers.client.Mc;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.qeekers.client.mixin.StylesOverlayAccessor;
import net.qeekers.client.ui.StylesScreen;
import net.qeekers.client.ui.Ui;

import java.util.concurrent.ThreadLocalRandom;

/** Was die Kacheln im Spiel machen. Alles läuft nur bei einem selbst, der Server bekommt nichts davon mit. */
public final class Styles {
    private static final ParticleOptions[] KILL = {null, ParticleTypes.ELECTRIC_SPARK, ParticleTypes.HEART, ParticleTypes.FLAME, ParticleTypes.SOUL, ParticleTypes.TOTEM_OF_UNDYING, ParticleTypes.FIREWORK};
    private static final ParticleOptions[] HIT = {null, ParticleTypes.ELECTRIC_SPARK, ParticleTypes.HEART, ParticleTypes.SNOWFLAKE, ParticleTypes.HAPPY_VILLAGER};
    private static final ParticleOptions[] MACE = {null, ParticleTypes.CLOUD, ParticleTypes.FLAME, ParticleTypes.END_ROD};
    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    private static boolean shift, armed, released;
    private static long tapAt, armedAt, noteAt;
    private static String note = "";
    private static LivingEntity target;
    private static int targetTicks;

    private Styles() {}

    /** Vor dem Minecraft-Tick: fängt die Wegwerf-Taste ab, solange nicht zweimal gedrückt wurde. */
    public static void before(Minecraft mc) {
        if (mc.player == null || Mc.screen() != null || StyleDefs.get("drop") == 0) return;
        long now = System.currentTimeMillis();
        if (armed && now - armedAt > 1500) armed = false;
        if (!mc.options.keyDrop.isDown()) released = true;
        ItemStack s = mc.player.getMainHandItem();
        if (!valuable(s) || armed && released) return;
        boolean any = false;
        while (mc.options.keyDrop.consumeClick()) any = true;
        if (any && !armed) { armed = true; released = false; armedAt = noteAt = now; note = "Nochmal drücken zum Wegwerfen"; }
    }

    public static void tick(Minecraft mc) {
        Sorter.tick(mc);
        boolean free = Mc.screen() == null && mc.player != null;
        StyleDefs.zoomKey = free && StyleDefs.get("zoom") > 0 && Mc.key(InputConstants.KEY_C);
        // Linke Shift-Taste zweimal kurz tippen, im Stehen (sonst geht das Menü beim Schleichen und Bauen auf)
        boolean down = Mc.key(InputConstants.KEY_LSHIFT);
        if (down && !shift && free) {
            long now = System.currentTimeMillis();
            if (now - tapAt < 400 && still(mc)) { tapAt = 0; shift = true; Mc.screen(new StylesScreen(null)); return; }
            tapAt = now;
        }
        shift = down;
        if (target != null) {
            if (target.getHealth() <= 0 || target.deathTime > 0) { burst(mc, target, KILL[StyleDefs.get("kill")]); target = null; }
            else if (++targetTicks > 100) target = null;
        }
    }

    private static boolean still(Minecraft mc) {
        return !(mc.options.keyUp.isDown() || mc.options.keyDown.isDown() || mc.options.keyLeft.isDown() || mc.options.keyRight.isDown()
            || mc.options.keyJump.isDown() || mc.options.keyUse.isDown() || mc.options.keyAttack.isDown());
    }

    private static boolean valuable(ItemStack s) { return !s.isEmpty() && (s.isDamageableItem() || s.hasFoil() || String.valueOf(s.getItem()).endsWith("totem_of_undying")); }

    public static boolean blast(ItemStack s) { return !s.isEmpty() && s.isDamageableItem() && String.valueOf(s.getEnchantments()).contains("blast_protection"); }

    public static void attack(Entity e) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.player.isSpectator()) return;
        if (e instanceof LivingEntity l) { target = l; targetTicks = 0; }
        ParticleOptions h = HIT[StyleDefs.get("hit")], m = MACE[StyleDefs.get("mace")];
        ThreadLocalRandom r = ThreadLocalRandom.current();
        if (h != null) for (int i = 0; i < 9; i++) add(mc, h, e.getX() + r.nextDouble(-0.45, 0.45), e.getY() + e.getBbHeight() * r.nextDouble(0.35, 0.95), e.getZ() + r.nextDouble(-0.45, 0.45), r.nextDouble(-0.12, 0.12), r.nextDouble(0, 0.14), r.nextDouble(-0.12, 0.12));
        if (m != null && mc.player.fallDistance > 1.5 && String.valueOf(mc.player.getMainHandItem().getItem()).endsWith("mace"))
            for (int i = 0; i < 48; i++) { double a = i * Math.PI / 24; add(mc, m, e.getX() + Math.cos(a) * 0.6, e.getY() + 0.12, e.getZ() + Math.sin(a) * 0.6, Math.cos(a) * 0.32, 0.03, Math.sin(a) * 0.32); }
    }

    private static void burst(Minecraft mc, LivingEntity e, ParticleOptions p) {
        if (p == null) return;
        ThreadLocalRandom r = ThreadLocalRandom.current();
        if (p == ParticleTypes.ELECTRIC_SPARK) { // Blitz: Zacken vom Himmel bis zum Gegner
            double x = e.getX(), z = e.getZ();
            for (int y = 0; y < 90; y++) { if (y % 7 == 0) { x = e.getX() + r.nextDouble(-0.7, 0.7) * Math.min(1, y / 14d); z = e.getZ() + r.nextDouble(-0.7, 0.7) * Math.min(1, y / 14d); } add(mc, ParticleTypes.END_ROD, x, e.getY() + y * 0.13, z, 0, 0, 0); }
        }
        for (int i = 0; i < 46; i++) {
            double a = r.nextDouble(Math.PI * 2), v = r.nextDouble(0.05, 0.28);
            add(mc, p, e.getX(), e.getY() + e.getBbHeight() * r.nextDouble(0.2, 0.9), e.getZ(), Math.cos(a) * v, r.nextDouble(0.02, 0.3), Math.sin(a) * v);
        }
    }

    private static void add(Minecraft mc, ParticleOptions p, double x, double y, double z, double vx, double vy, double vz) { mc.particleEngine.createParticle(p, x, y, z, vx, vy, vz); }

    /** Neue Trefferfarbe sofort übernehmen. */
    public static void refreshHit() { ((StylesOverlayAccessor) Minecraft.getInstance().gameRenderer).qeekers$overlay(new OverlayTexture()); }

    public static void hud(GuiGraphicsExtractor ctx, Minecraft mc) {
        int h = ctx.guiHeight(), w = ctx.guiWidth();
        if (StyleDefs.get("armor") > 0) {
            int y = h / 2 - 38, tint = StyleDefs.BLAST[StyleDefs.get("blast")];
            for (EquipmentSlot slot : ARMOR) {
                ItemStack s = mc.player.getItemBySlot(slot);
                if (s.isEmpty()) continue;
                int left = s.isDamageableItem() ? Math.round(100f * (s.getMaxDamage() - s.getDamageValue()) / s.getMaxDamage()) : 100;
                String t = left + " %";
                Ui.box(ctx, 5, y, 26 + mc.font.width(t), 18, 0x99101014);
                if (tint != 0 && blast(s)) Ui.frame(ctx, 5, y, 26 + mc.font.width(t), 18, tint);
                ctx.item(s, 7, y + 1);
                ctx.text(mc.font, t, 26, y + 5, left > 60 ? 0xFF7DF29A : left > 25 ? 0xFFFFD228 : 0xFFFF6B6B);
                y += 20;
            }
        }
        long age = System.currentTimeMillis() - noteAt;
        if (age < 1500) {
            int tw = mc.font.width(note);
            Ui.box(ctx, (w - tw) / 2 - 6, h - 78, tw + 12, 15, 0xCC101014);
            ctx.text(mc.font, note, (w - tw) / 2, h - 74, 0xFFFFFFFF);
        }
    }
}
