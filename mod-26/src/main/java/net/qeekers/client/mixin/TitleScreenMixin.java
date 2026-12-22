package net.qeekers.client.mixin;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.TitleScreen;
import net.qeekers.client.QeekersClient;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Zeigt "Qeekers Client" oben links im Hauptmenü. */
@Mixin(TitleScreen.class)
public abstract class TitleScreenMixin {

    @Inject(method = "extractRenderState", at = @At("TAIL"))
    private void qeekers$branding(GuiGraphicsExtractor context, int mouseX, int mouseY, float delta, CallbackInfo ci) {
        context.text(Minecraft.getInstance().font,
                QeekersClient.NAME + " 2.0", 4, 4, 0xFFFFFFFF);
    }
}
