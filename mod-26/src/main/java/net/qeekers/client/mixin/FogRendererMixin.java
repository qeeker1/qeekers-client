package net.qeekers.client.mixin;

import net.minecraft.client.Camera;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.fog.FogRenderer;
import net.qeekers.client.sky.Skies;
import org.joml.Vector4f;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Nebel in der Farbe des Horizonts, damit Landschaft und eigener Himmel zusammenpassen. */
@Mixin(FogRenderer.class)
public class FogRendererMixin {
    @Inject(method = "computeFogColor", at = @At("RETURN"))
    private void qeekers$fog(Camera camera, float tick, ClientLevel world, int distance, float darkness, Vector4f out, CallbackInfo ci) {
        Skies.Sky s = Skies.active(camera);
        if (s != null) out.set(s.r(), s.g(), s.b(), 1f);
    }
}
