package net.qeekers.client.emotes;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.util.InputUtil;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;

/** Emote-Rad: B halten, mit der Maus zeigen, B loslassen (oder klicken). */
public class EmoteWheelScreen extends Screen {
    private int hovered = -1;

    public EmoteWheelScreen() { super(Text.literal("Emotes")); }

    @Override
    public boolean shouldPause() { return false; }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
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
            ctx.drawBorder(x - 42, y - 13, 84, 26, on ? 0xFFFFD228 : 0x55FFFFFF);
            ctx.drawCenteredTextWithShadow(textRenderer, e == null ? "–" : e.name(), x, y - 4, on ? 0xFF111111 : 0xFFFFFFFF);
        }
        ctx.fill(cx - 22, cy - 10, cx + 22, cy + 10, 0xCC141418);
        ctx.drawCenteredTextWithShadow(textRenderer, "Emotes", cx, cy - 4, 0xFFFFD228);
    }

    @Override
    public void tick() {
        if (client != null && !InputUtil.isKeyPressed(client.getWindow().getHandle(), GLFW.GLFW_KEY_B)) choose();
    }

    @Override
    public boolean mouseClicked(double mouseX, double mouseY, int button) { choose(); return true; }

    private void choose() {
        String id = hovered >= 0 ? EmoteManager.wheel().get(hovered) : "";
        close();
        if (id != null && !id.isEmpty()) EmoteManager.playLocal(id);
    }
}
