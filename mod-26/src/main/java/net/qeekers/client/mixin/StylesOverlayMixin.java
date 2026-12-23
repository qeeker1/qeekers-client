package net.qeekers.client.mixin;

import net.minecraft.client.renderer.texture.OverlayTexture;
import net.qeekers.client.styles.StyleDefs;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

/** Farbe, in der getroffene Gegner aufleuchten. */
@Mixin(OverlayTexture.class)
public class StylesOverlayMixin {
    @ModifyConstant(method = "<init>", constant = @Constant(intValue = -1291911168))
    private int qeekers$hitColor(int old) { return StyleDefs.hitColor(old); }
}
