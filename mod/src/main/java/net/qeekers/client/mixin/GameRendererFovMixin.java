package net.qeekers.client.mixin;

import net.minecraft.client.render.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Sprinten und Tempo-Tränke weiten das Sichtfeld zusätzlich. Ab 180 Grad stünde das Bild auf dem Kopf, deshalb ist bei 165 Schluss. */
@Mixin(GameRenderer.class)
public class GameRendererFovMixin {
    @Inject(method = "getFov", at = @At("RETURN"), cancellable = true)
    private void qeekers$limit(CallbackInfoReturnable<Double> cir) { if (cir.getReturnValue() > 165) cir.setReturnValue(165d); }
}
