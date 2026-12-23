package net.qeekers.client.mixin;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.TitleScreen;
import net.minecraft.client.util.InputUtil;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.styles.Styles;
import net.qeekers.client.ui.QeekersMenuScreen;
import net.qeekers.client.ui.QeekersTitleScreen;
import org.lwjgl.glfw.GLFW;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(MinecraftClient.class)
public class MinecraftClientTickMixin {
    @Unique private boolean qeekers$menuKey;

    @Inject(method = "tick", at = @At("HEAD"))
    private void qeekers$before(CallbackInfo ci) { Styles.before((MinecraftClient) (Object) this); }

    @Inject(method = "tick", at = @At("TAIL"))
    private void qeekers$tick(CallbackInfo ci) {
        MinecraftClient mc = (MinecraftClient) (Object) this;
        EmoteManager.tick(mc);
        Styles.tick(mc);
        // Rechte Shift-Taste öffnet das Qeekers-Menü (im Spiel oder im Startbildschirm)
        boolean down = InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_RIGHT_SHIFT);
        if (down && !qeekers$menuKey && (mc.currentScreen == null && mc.player != null
                || mc.currentScreen instanceof TitleScreen || mc.currentScreen instanceof QeekersTitleScreen))
            mc.setScreen(new QeekersMenuScreen(mc.currentScreen));
        qeekers$menuKey = down;
    }
}
