package net.qeekers.client.mixin;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(net.minecraft.client.gui.Hud.class)
public class InGameHudMixin {
    @Inject(method = "extractRenderState", at = @At("TAIL"))
    private void qeekers$hud(GuiGraphicsExtractor ctx, net.minecraft.client.DeltaTracker tick, CallbackInfo ci) { net.qeekers.client.ui.Hud.render(ctx); }
}
