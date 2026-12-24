package net.qeekers.client.ui;

import net.qeekers.client.Mc;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.qeekers.client.QeekersConfig;

import java.time.LocalTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;

/** Kleine Anzeige oben links: FPS, Ping, Koordinaten, Uhrzeit. */
public final class Hud {
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("HH:mm");

    private Hud() {}

    public static void render(GuiGraphicsExtractor ctx) {
        Minecraft mc = Minecraft.getInstance();
        QeekersConfig c = QeekersConfig.get();
        if (Mc.screen() instanceof StylesScreen) return; // dort liegt der Titel an derselben Stelle
        if (mc.player == null || Mc.hudHidden()) return;
        List<String> lines = new ArrayList<>();
        if (c.hudFps) lines.add(mc.getFps() + " FPS");
        if (c.hudPing && mc.getConnection() != null) {
            PlayerInfo e = mc.getConnection().getPlayerInfo(mc.player.getUUID());
            if (e != null) lines.add(e.getLatency() + " ms");
        }
        if (c.hudCoords) lines.add(mc.player.getBlockX() + " / " + mc.player.getBlockY() + " / " + mc.player.getBlockZ());
        if (c.hudClock) lines.add(LocalTime.now().format(TIME));
        int y = 5;
        for (String s : lines) {
            Ui.box(ctx, 5, y, mc.font.width(s) + 10, 14, 0x99101014);
            ctx.text(mc.font, s, 10, y + 3, 0xFFFFFFFF);
            y += 16;
        }
        net.qeekers.client.styles.Styles.hud(ctx, mc);
    }
}
