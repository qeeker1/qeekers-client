package net.qeekers.client.styles;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.util.InputUtil;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.LivingEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.qeekers.client.mixin.StylesOverlayAccessor;
import net.qeekers.client.ui.StylesScreen;
import net.qeekers.client.ui.Ui;
import org.lwjgl.glfw.GLFW;

import java.util.concurrent.ThreadLocalRandom;

/** Was die Kacheln im Spiel machen. Alles läuft nur bei einem selbst, der Server bekommt nichts davon mit. */
public final class Styles {
    private static final ParticleEffect[] KILL = {null, ParticleTypes.ELECTRIC_SPARK, ParticleTypes.HEART, ParticleTypes.FLAME, ParticleTypes.SOUL, ParticleTypes.TOTEM_OF_UNDYING, ParticleTypes.FIREWORK};
    private static final ParticleEffect[] HIT = {null, ParticleTypes.ELECTRIC_SPARK, ParticleTypes.HEART, ParticleTypes.SNOWFLAKE, ParticleTypes.HAPPY_VILLAGER};
    private static final ParticleEffect[] MACE = {null, ParticleTypes.CLOUD, ParticleTypes.FLAME, ParticleTypes.END_ROD};
    private static final EquipmentSlot[] ARMOR = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};

    private static boolean shift, armed, released;
    private static long tapAt, armedAt, noteAt;
    private static String note = "";
    private static LivingEntity target;
    private static int targetTicks;

    private Styles() {}

    /** Vor dem Minecraft-Tick: fängt die Wegwerf-Taste ab, solange nicht zweimal gedrückt wurde. */
    public static void before(MinecraftClient mc) {
        if (mc.player == null || mc.currentScreen != null || StyleDefs.get("drop") == 0) return;
        long now = System.currentTimeMillis();
        if (armed && now - armedAt > 1500) armed = false;
        if (!mc.options.dropKey.isPressed()) released = true;
        ItemStack s = mc.player.getMainHandStack();
        if (!valuable(s) || armed && released) return;
        boolean any = false;
        while (mc.options.dropKey.wasPressed()) any = true;
        if (any && !armed) { armed = true; released = false; armedAt = noteAt = now; note = "Nochmal drücken zum Wegwerfen"; }
    }

    public static void tick(MinecraftClient mc) {
        Sorter.tick(mc);
        boolean free = mc.currentScreen == null && mc.player != null;
        StyleDefs.zoomKey = free && StyleDefs.get("zoom") > 0 && InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_C);
        // Linke Shift-Taste zweimal kurz tippen, im Stehen (sonst geht das Menü beim Schleichen und Bauen auf)
        boolean down = InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_LEFT_SHIFT);
        if (down && !shift && free) {
            long now = System.currentTimeMillis();
            if (now - tapAt < 400 && still(mc)) { tapAt = 0; shift = true; mc.setScreen(new StylesScreen(null)); return; }
            tapAt = now;
        }
        shift = down;
        if (target != null) {
            if (target.getHealth() <= 0 || target.deathTime > 0) { burst(mc, target, KILL[StyleDefs.get("kill")]); target = null; }
            else if (++targetTicks > 100) target = null;
        }
    }

    private static boolean still(MinecraftClient mc) {
        return !(mc.options.forwardKey.isPressed() || mc.options.backKey.isPressed() || mc.options.leftKey.isPressed() || mc.options.rightKey.isPressed()
            || mc.options.jumpKey.isPressed() || mc.options.useKey.isPressed() || mc.options.attackKey.isPressed());
    }

    private static boolean valuable(ItemStack s) { return !s.isEmpty() && (s.isDamageable() || s.hasGlint() || String.valueOf(s.getItem()).endsWith("totem_of_undying")); }

    public static boolean blast(ItemStack s) { return !s.isEmpty() && s.isDamageable() && String.valueOf(s.getEnchantments()).contains("blast_protection"); }

    public static void attack(Entity e) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.player == null || mc.player.isSpectator()) return;
        if (e instanceof LivingEntity l) { target = l; targetTicks = 0; }
        ParticleEffect h = HIT[StyleDefs.get("hit")], m = MACE[StyleDefs.get("mace")];
        ThreadLocalRandom r = ThreadLocalRandom.current();
        if (h != null) for (int i = 0; i < 9; i++) add(mc, h, e.getX() + r.nextDouble(-0.45, 0.45), e.getY() + e.getHeight() * r.nextDouble(0.35, 0.95), e.getZ() + r.nextDouble(-0.45, 0.45), r.nextDouble(-0.12, 0.12), r.nextDouble(0, 0.14), r.nextDouble(-0.12, 0.12));
        if (m != null && mc.player.fallDistance > 1.5 && String.valueOf(mc.player.getMainHandStack().getItem()).endsWith("mace"))
            for (int i = 0; i < 48; i++) { double a = i * Math.PI / 24; add(mc, m, e.getX() + Math.cos(a) * 0.6, e.getY() + 0.12, e.getZ() + Math.sin(a) * 0.6, Math.cos(a) * 0.32, 0.03, Math.sin(a) * 0.32); }
    }

    private static void burst(MinecraftClient mc, LivingEntity e, ParticleEffect p) {
        if (p == null) return;
        ThreadLocalRandom r = ThreadLocalRandom.current();
        if (p == ParticleTypes.ELECTRIC_SPARK) { // Blitz: Zacken vom Himmel bis zum Gegner
            double x = e.getX(), z = e.getZ();
            for (int y = 0; y < 90; y++) { if (y % 7 == 0) { x = e.getX() + r.nextDouble(-0.7, 0.7) * Math.min(1, y / 14d); z = e.getZ() + r.nextDouble(-0.7, 0.7) * Math.min(1, y / 14d); } add(mc, ParticleTypes.END_ROD, x, e.getY() + y * 0.13, z, 0, 0, 0); }
        }
        for (int i = 0; i < 46; i++) {
            double a = r.nextDouble(Math.PI * 2), v = r.nextDouble(0.05, 0.28);
            add(mc, p, e.getX(), e.getY() + e.getHeight() * r.nextDouble(0.2, 0.9), e.getZ(), Math.cos(a) * v, r.nextDouble(0.02, 0.3), Math.sin(a) * v);
        }
    }

    private static void add(MinecraftClient mc, ParticleEffect p, double x, double y, double z, double vx, double vy, double vz) { mc.particleManager.addParticle(p, x, y, z, vx, vy, vz); }

    /** Neue Trefferfarbe sofort übernehmen. */
    public static void refreshHit() { ((StylesOverlayAccessor) MinecraftClient.getInstance().gameRenderer).qeekers$overlay(new OverlayTexture()); }

    public static void hud(DrawContext ctx, MinecraftClient mc) {
        int h = ctx.getScaledWindowHeight(), w = ctx.getScaledWindowWidth();
        if (StyleDefs.get("armor") > 0) {
            int y = h / 2 - 38, tint = StyleDefs.BLAST[StyleDefs.get("blast")];
            for (EquipmentSlot slot : ARMOR) {
                ItemStack s = mc.player.getEquippedStack(slot);
                if (s.isEmpty()) continue;
                int left = s.isDamageable() ? Math.round(100f * (s.getMaxDamage() - s.getDamage()) / s.getMaxDamage()) : 100;
                String t = left + " %";
                Ui.box(ctx, 5, y, 26 + mc.textRenderer.getWidth(t), 18, 0x99101014);
                if (tint != 0 && blast(s)) Ui.frame(ctx, 5, y, 26 + mc.textRenderer.getWidth(t), 18, tint);
                ctx.drawItem(s, 7, y + 1);
                ctx.drawTextWithShadow(mc.textRenderer, t, 26, y + 5, left > 60 ? 0xFF7DF29A : left > 25 ? 0xFFFFD228 : 0xFFFF6B6B);
                y += 20;
            }
        }
        long age = System.currentTimeMillis() - noteAt;
        if (age < 1500) {
            int tw = mc.textRenderer.getWidth(note);
            Ui.box(ctx, (w - tw) / 2 - 6, h - 78, tw + 12, 15, 0xCC101014);
            ctx.drawTextWithShadow(mc.textRenderer, note, (w - tw) / 2, h - 74, 0xFFFFFFFF);
        }
    }
}
