package net.qeekers.client.mixin;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.client.gui.screen.TitleScreen;
import net.qeekers.client.QeekersConfig;
import net.qeekers.client.ui.QeekersTitleScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;

/** Eigener Startbildschirm statt des normalen (im Menü abschaltbar). */
@Mixin(MinecraftClient.class)
public class MinecraftClientScreenMixin {
    @ModifyVariable(method = "setScreen", at = @At("HEAD"), argsOnly = true)
    private Screen qeekers$title(Screen screen) {
        return screen instanceof TitleScreen && QeekersConfig.get().titleScreen ? new QeekersTitleScreen() : screen;
    }
}
