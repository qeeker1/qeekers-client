package net.qeekers.client.mixin;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.buffers.GpuBuffer;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SkyRenderer;
import net.minecraft.client.renderer.texture.AbstractTexture;
import net.qeekers.client.Mc;
import net.qeekers.client.sky.Skies;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Eigener Himmel: gezeichnet wie der End-Himmel, nur mit unserem Bild und unserem Würfel. Sonne, Mond und Sterne entfallen. */
@Mixin(SkyRenderer.class)
public abstract class SkyRenderingMixin {
    @Shadow @Final @Mutable private GpuBuffer endSkyBuffer;
    @Shadow @Final @Mutable private AbstractTexture endSkyTexture;
    @Shadow public abstract void renderEndSky();
    @Inject(method = "renderSkyDisc", at = @At("HEAD"), cancellable = true)
    private void qeekers$sky(int color, CallbackInfo ci) {
        Skies.Sky s = Skies.active(Mc.camera());
        if (s == null) return;
        GpuBuffer b = endSkyBuffer; AbstractTexture t = endSkyTexture;
        RenderSystem.getModelViewStack().pushMatrix().rotateY(Skies.angle());
        try {
            endSkyBuffer = Skies.box();
            endSkyTexture = Minecraft.getInstance().getTextureManager().getTexture(s.texture());
            renderEndSky();
        } finally { endSkyBuffer = b; endSkyTexture = t; RenderSystem.getModelViewStack().popMatrix(); }
        ci.cancel();
    }
    @Inject(method = {"renderSunMoonAndStars", "renderSunriseAndSunset", "renderDarkDisc"}, at = @At("HEAD"), cancellable = true)
    private void qeekers$aus(CallbackInfo ci) { if (Skies.active(Mc.camera()) != null) ci.cancel(); }
}
