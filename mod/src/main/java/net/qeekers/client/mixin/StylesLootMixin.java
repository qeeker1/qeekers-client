package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.render.entity.ItemEntityRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.qeekers.client.styles.StyleDefs;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Sachen am Boden größer oder kleiner. */
@Mixin(ItemEntityRenderer.class)
public class StylesLootMixin {
    private static final String R = "render(Lnet/minecraft/entity/ItemEntity;FFLnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/VertexConsumerProvider;I)V";

    @Inject(method = R, at = @At("HEAD"))
    private void qeekers$small(CallbackInfo ci, @Local(argsOnly = true) MatrixStack matrices) { matrices.push(); float s = StyleDefs.loot(); matrices.scale(s, s, s); }

    @Inject(method = R, at = @At("RETURN"))
    private void qeekers$back(CallbackInfo ci, @Local(argsOnly = true) MatrixStack matrices) { matrices.pop(); }
}
