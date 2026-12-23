package net.qeekers.client.ui;

import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.multiplayer.ConnectScreen;
import net.minecraft.client.gui.screen.multiplayer.MultiplayerScreen;
import net.minecraft.client.gui.screen.option.OptionsScreen;
import net.minecraft.client.gui.screen.world.SelectWorldScreen;
import net.minecraft.client.network.ServerAddress;
import net.minecraft.client.network.ServerInfo;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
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

    public QeekersTitleScreen() { super(Text.literal(QeekersClient.NAME)); }

    @Override
    public boolean shouldCloseOnEsc() { return false; }

    @Override
    protected void init() {
        buttons.clear();
        int w = 200, h = 20, gap = 4, x = width / 2 - w / 2;
        logoY = Math.max(8, height / 2 - 108);
        int y = logoY + 74;
        buttons.add(new Btn(x, y, w, h, "ThunderSMP beitreten", true, this::joinServer)); y += h + gap;
        buttons.add(new Btn(x, y, w, h, "Einzelspieler", false, () -> client.setScreen(new SelectWorldScreen(this)))); y += h + gap;
        buttons.add(new Btn(x, y, w, h, "Mehrspieler", false, () -> client.setScreen(new MultiplayerScreen(this)))); y += h + gap;
        buttons.add(new Btn(x, y, w, h, "Qeekers-Menü", false, () -> client.setScreen(new QeekersMenuScreen(this)))); y += h + gap;
        int half = (w - gap) / 2;
        buttons.add(new Btn(x, y, half, h, "Optionen", false, () -> client.setScreen(new OptionsScreen(this, client.options))));
        buttons.add(new Btn(x + half + gap, y, half, h, "Beenden", false, () -> client.scheduleStop()));
    }

    private void joinServer() {
        ServerInfo info = new ServerInfo("ThunderSMP", SERVER, ServerInfo.ServerType.OTHER);
        ConnectScreen.connect(this, client, ServerAddress.parse(SERVER), info, false);
    }

    @Override
    public void renderBackground(DrawContext ctx, int mouseX, int mouseY, float delta) { } // eigener Hintergrund in render()

    @Override
    public void render(DrawContext ctx, int mouseX, int mouseY, float delta) {
        ctx.fill(0, 0, width, height, 0xFF08080C);
        Skies.Sky s = Skies.byId(QeekersConfig.get().menuSky);
        if (s != null) Ui.skyMoving(ctx, s, width, height, mouseX / (float) width - 0.5f);
        ctx.fillGradient(0, 0, width, height, 0x33000000, 0xA6000000);
        ctx.drawTexture(Ui.LOGO, width / 2 - 20, logoY, 40, 40, 0, 0, 128, 128, 128, 128);
        ctx.getMatrices().push();
        ctx.getMatrices().translate(width / 2f, logoY + 46, 0);
        ctx.getMatrices().scale(2f, 2f, 1f);
        ctx.drawCenteredTextWithShadow(textRenderer, "Qeekers", 0, 0, Ui.WHITE);
        ctx.getMatrices().pop();
        for (Btn b : buttons) Ui.button(ctx, textRenderer, b.x, b.y, b.w, b.h, b.label, Ui.in(mouseX, mouseY, b.x, b.y, b.w, b.h), b.strong);
        ctx.drawTextWithShadow(textRenderer, "Angemeldet als " + client.getSession().getUsername(), 6, height - 12, Ui.GREY);
        String note = "Kein offizielles Minecraft-Produkt";
        ctx.drawTextWithShadow(textRenderer, note, width - textRenderer.getWidth(note) - 6, height - 12, Ui.GREY);
    }

    @Override
    public boolean mouseClicked(double mx, double my, int button) {
        if (button == 0) for (Btn b : List.copyOf(buttons)) if (Ui.in(mx, my, b.x, b.y, b.w, b.h)) {
            client.getSoundManager().play(PositionedSoundInstance.master(SoundEvents.UI_BUTTON_CLICK, 1f));
            b.run.run();
            return true;
        }
        return false;
    }
}
