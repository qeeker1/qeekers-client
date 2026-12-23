package net.qeekers.client.mixin;

import net.minecraft.client.option.GameOptions;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

/** Sichtfeld-Regler geht über „Quake Pro“ (110) hinaus bis 150. */
@Mixin(GameOptions.class)
public class GameOptionsFovMixin {
    @ModifyConstant(method = "<init>", constant = @Constant(intValue = 110), allow = 1)
    private int qeekers$maxFov(int old) { return 150; }
}
