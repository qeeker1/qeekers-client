package net.qeekers.client.mixin;

import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Mutable;
import org.spongepowered.asm.mixin.gen.Accessor;

@Mixin(GameRenderer.class)
public interface StylesOverlayAccessor {
    @Mutable @Accessor("overlayTexture") void qeekers$overlay(OverlayTexture t);
}
