package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.renderer.ItemInHandRenderer;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.qeekers.client.styles.StyleDefs;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Totem in der Hand kleiner: ein Stück nach unten und nach hinten. */
@Mixin(ItemInHandRenderer.class)
public class StylesHandMixin {
    @Inject(method = "renderArmWithItem", at = @At("HEAD"))
    private void qeekers$small(CallbackInfo ci, @Local(argsOnly = true) PoseStack matrices, @Local(argsOnly = true) ItemStack stack) {
        matrices.pushPose();
        if (stack.getItem() == Items.TOTEM_OF_UNDYING && StyleDefs.totemSmall()) matrices.translate(0f, -0.26f, -0.42f);
    }

    @Inject(method = "renderArmWithItem", at = @At("RETURN"))
    private void qeekers$back(CallbackInfo ci, @Local(argsOnly = true) PoseStack matrices) { matrices.popPose(); }
}
