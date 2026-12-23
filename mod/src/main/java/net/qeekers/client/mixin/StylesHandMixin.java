package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.render.item.HeldItemRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.qeekers.client.styles.StyleDefs;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Totem in der Hand kleiner: ein Stück nach unten und nach hinten. */
@Mixin(HeldItemRenderer.class)
public class StylesHandMixin {
    @Inject(method = "renderFirstPersonItem", at = @At("HEAD"))
    private void qeekers$small(CallbackInfo ci, @Local(argsOnly = true) MatrixStack matrices, @Local(argsOnly = true) ItemStack stack) {
        matrices.push();
        if (stack.getItem() == Items.TOTEM_OF_UNDYING && StyleDefs.totemSmall()) matrices.translate(0f, -0.26f, -0.42f);
    }

    @Inject(method = "renderFirstPersonItem", at = @At("RETURN"))
    private void qeekers$back(CallbackInfo ci, @Local(argsOnly = true) MatrixStack matrices) { matrices.pop(); }
}
