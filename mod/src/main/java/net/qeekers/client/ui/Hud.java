package net.qeekers.client.ui;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.network.PlayerListEntry;
import net.qeekers.client.QeekersConfig;

import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;

/** Kleine Anzeige oben links: FPS, Ping, Koordinaten, Uhrzeit. */
public final class Hud {
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm");

    private Hud() {}

    public static void render(DrawContext ctx) {
        MinecraftClient mc = MinecraftClient.getInstance();
        QeekersConfig c = QeekersConfig.get();
        if (mc.currentScreen instanceof StylesScreen) return; // dort liegt der Titel an derselben Stelle
        if (mc.player == null || mc.options.hudHidden || mc.getDebugHud().shouldShowDebugHud()) return;
        List<String> lines = new ArrayList<>();
        if (c.hudFps) lines.add(mc.getCurrentFps() + " FPS");
        if (c.hudPing && mc.getNetworkHandler() != null) {
            PlayerListEntry e = mc.getNetworkHandler().getPlayerListEntry(mc.player.getUuid());
            if (e != null) lines.add(e.getLatency() + " ms");
        }
        if (c.hudCoords) lines.add(mc.player.getBlockX() + " / " + mc.player.getBlockY() + " / " + mc.player.getBlockZ());
        if (c.hudClock) lines.add(LocalTime.now().format(TIME));
        int y = 5;
        for (String s : lines) {
            Ui.box(ctx, 5, y, mc.textRenderer.getWidth(s) + 10, 14, 0x99101014);
            ctx.drawTextWithShadow(mc.textRenderer, s, 10, y + 3, 0xFFFFFFFF);
            y += 16;
        }
        net.qeekers.client.styles.Styles.hud(ctx, mc);
    }
}
