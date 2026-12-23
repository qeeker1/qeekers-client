package net.qeekers.client.ui;

import com.mojang.blaze3d.platform.InputConstants;
import net.qeekers.client.Mc;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.ConnectScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.multiplayer.JoinMultiplayerScreen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.gui.screens.worldselection.SelectWorldScreen;
import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.client.multiplayer.resolver.ServerAddress;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.qeekers.client.QeekersClient;
import net.qeekers.client.QeekersConfig;
import net.qeekers.client.sky.Skies;

import java.util.ArrayList;
import java.util.List;

/** Startbildschirm des Clients: Himmel im Hintergrund, Logo, wenige klare Knöpfe. */
public class QeekersTitleScreen extends Screen {
    private static final String SERVER = "thundersmp.my-mc.net";

    private record Btn(int x, int y, int w, int h, String label, boolean strong, Runnable run) {}

    private final List<Btn> buttons = new ArrayList<>();
    private int logoY;

    public QeekersTitleScreen() { super(Component.literal(QeekersClient.NAME)); }

    @Override
    public boolean shouldCloseOnEsc() { return false; }

    @Override
    protected void init() {
        buttons.clear();
        int w = 200, h = 20, gap = 4, x = width / 2 - w / 2;
        logoY = Math.max(8, height / 2 - 108);
        int y = logoY + 74;
        buttons.add(new Btn(x, y, w, h, "ThunderSMP beitreten", true, this::joinServer)); y += h + gap;
        buttons.add(new Btn(x, y, w, h, "Einzelspieler", false, () -> Mc.screen(new SelectWorldScreen(this)))); y += h + gap;
        buttons.add(new Btn(x, y, w, h, "Mehrspieler", false, () -> Mc.screen(new JoinMultiplayerScreen(this)))); y += h + gap;
        buttons.add(new Btn(x, y, w, h, "Qeekers-Menü", false, () -> Mc.screen(new QeekersMenuScreen(this)))); y += h + gap;
        int half = (w - gap) / 2;
        buttons.add(new Btn(x, y, half, h, "Optionen", false, () -> Mc.screen(Mc.options(this))));
        buttons.add(new Btn(x + half + gap, y, half, h, "Beenden", false, () -> minecraft.stop()));
    }

    private void joinServer() {
        ServerData info = new ServerData("ThunderSMP", SERVER, ServerData.Type.OTHER);
        ConnectScreen.startConnecting(this, minecraft, ServerAddress.parseString(SERVER), info, false, null);
    }

    @Override
    public void extractBackground(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void extractRenderState(GuiGraphicsExtractor ctx, int mouseX, int mouseY, float delta) {
        ctx.fill(0, 0, width, height, 0xFF08080C);
        Skies.Sky s = Skies.byId(QeekersConfig.get().menuSky);
        if (s != null) Ui.skyMoving(ctx, s, width, height, mouseX / (float) width - 0.5f);
        ctx.fillGradient(0, 0, width, height, 0x33000000, 0xA6000000);
        ctx.blit(net.minecraft.client.renderer.RenderPipelines.GUI_TEXTURED, Ui.LOGO, width / 2 - 20, logoY, 0, 0, 40, 40, 128, 128, 128, 128);
        ctx.pose().pushMatrix();
        ctx.pose().translate(width / 2f, logoY + 46);
        ctx.pose().scale(2f, 2f);
        ctx.centeredText(font, "Qeekers", 0, 0, Ui.WHITE);
        ctx.pose().popMatrix();
        for (Btn b : buttons) Ui.button(ctx, font, b.x, b.y, b.w, b.h, b.label, Ui.in(mouseX, mouseY, b.x, b.y, b.w, b.h), b.strong);
        ctx.text(font, "Angemeldet als " + minecraft.getUser().getName(), 6, height - 12, Ui.GREY);
        String note = "Kein offizielles Minecraft-Produkt";
        ctx.text(font, note, width - font.width(note) - 6, height - 12, Ui.GREY);
    }

    @Override
    public boolean mouseClicked(net.minecraft.client.input.MouseButtonEvent click, boolean doubled) {
        double mx = click.x(), my = click.y(); int button = click.button();
        if (button == InputConstants.MOUSE_BUTTON_LEFT) for (Btn b : List.copyOf(buttons)) if (Ui.in(mx, my, b.x, b.y, b.w, b.h)) {
            minecraft.getSoundManager().play(Mc.click());
            b.run.run();
            return true;
        }
        return false;
    }
}
