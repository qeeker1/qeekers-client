package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.renderer.entity.EndCrystalRenderer;
import com.mojang.blaze3d.vertex.PoseStack;
import net.qeekers.client.styles.StyleDefs;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** End-Kristalle kleiner. */
@Mixin(EndCrystalRenderer.class)
public class StylesCrystalMixin {
    private static final String R = "submit(Lnet/minecraft/client/renderer/entity/state/EndCrystalRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/SubmitNodeCollector;Lnet/minecraft/client/renderer/state/level/CameraRenderState;)V";

    @Inject(method = R, at = @At("HEAD"))
    private void qeekers$small(CallbackInfo ci, @Local(argsOnly = true) PoseStack matrices) { matrices.pushPose(); float s = StyleDefs.crystal(); matrices.scale(s, s, s); }

    @Inject(method = R, at = @At("RETURN"))
    private void qeekers$back(CallbackInfo ci, @Local(argsOnly = true) PoseStack matrices) { matrices.popPose(); }
}
