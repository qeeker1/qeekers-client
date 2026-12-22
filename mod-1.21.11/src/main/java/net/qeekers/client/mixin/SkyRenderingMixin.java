package net.qeekers.client.mixin;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.SkyRendering;
import net.qeekers.client.sky.Skies;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Eigener Himmel statt Himmel, Sonne, Mond und Sternen von Minecraft. */
@Mixin(SkyRendering.class)
public class SkyRenderingMixin {
    @Unique private static boolean qeekers$on() { return Skies.active(MinecraftClient.getInstance().gameRenderer.getCamera()) != null; }

    @Inject(method = "renderTopSky", at = @At("HEAD"), cancellable = true)
    private void qeekers$sky(int color, CallbackInfo ci) {
        Skies.Sky s = Skies.active(MinecraftClient.getInstance().gameRenderer.getCamera());
        if (s != null) { Skies.draw(s); ci.cancel(); }
    }
    @Inject(method = {"renderSkyDark", "renderCelestialBodies", "renderGlowingSky"}, at = @At("HEAD"), cancellable = true)
    private void qeekers$aus(CallbackInfo ci) { if (qeekers$on()) ci.cancel(); }
}
