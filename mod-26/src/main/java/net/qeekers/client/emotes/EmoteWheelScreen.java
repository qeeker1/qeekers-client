package net.qeekers.client.emotes;

import net.qeekers.client.Mc;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

/** Emote-Rad: B halten, mit der Maus zeigen, B loslassen (oder klicken). */
public class EmoteWheelScreen extends Screen {
    private int hovered = -1;

    public EmoteWheelScreen() { super(Component.literal("Emotes")); }

    @Override
    public boolean isPauseScreen() { return false; }

    @Override
    public void extractBackground(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {
        int cx = width / 2, cy = height / 2, r = Math.min(width, height) / 4;
        ctx.fill(0, 0, width, height, 0x66000000);
        double dx = mouseX - cx, dy = mouseY - cy;
        hovered = Math.hypot(dx, dy) < 18 ? -1 : (int) Math.floorMod(Math.round(Math.atan2(dy, dx) / (Math.PI * 2) * 8 + 2), 8);
        for (int i = 0; i < 8; i++) {
            double a = i / 8.0 * Math.PI * 2 - Math.PI / 2;
            int x = cx + (int) (Math.cos(a) * r), y = cy + (int) (Math.sin(a) * r);
            String id = EmoteManager.wheel().get(i);
            EmoteDefs.Emote e = EmoteDefs.get(id);
            boolean on = i == hovered && e != null;
            ctx.fill(x - 42, y - 13, x + 42, y + 13, on ? 0xEEFFFFFF : 0xCC141418);
            ctx.outline(x - 42, y - 13, 84, 26, on ? 0xFFFFD228 : 0x55FFFFFF);
            ctx.centeredText(font, e == null ? "–" : e.name(), x, y - 4, on ? 0xFF111111 : 0xFFFFFFFF);
        }
        ctx.fill(cx - 22, cy - 10, cx + 22, cy + 10, 0xCC141418);
        ctx.centeredText(font, "Emotes", cx, cy - 4, 0xFFFFD228);
    }

    @Override
    public void tick() {
        if (minecraft != null && !Mc.key(InputConstants.KEY_B)) choose();
    }

    @Override
    public boolean mouseClicked(net.minecraft.client.input.MouseButtonEvent click, boolean doubled) { choose(); return true; }

    private void choose() {
        String id = hovered >= 0 ? EmoteManager.wheel().get(hovered) : "";
        onClose();
        if (id != null && !id.isEmpty()) EmoteManager.playLocal(id);
    }
}
