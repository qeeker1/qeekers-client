package net.qeekers.client.mixin;

import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.qeekers.client.styles.StyleDefs;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Große Totem-Animation ausblenden. */
@Mixin(GameRenderer.class)
public class StylesPopMixin {
    @Inject(method = "displayItemActivation", at = @At("HEAD"), cancellable = true)
    private void qeekers$noPop(ItemStack stack, CallbackInfo ci) { if (stack.getItem() == Items.TOTEM_OF_UNDYING && StyleDefs.totemNoPop()) ci.cancel(); }
}
