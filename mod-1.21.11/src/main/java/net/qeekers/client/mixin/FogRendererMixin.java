package net.qeekers.client.mixin;

import net.minecraft.client.render.Camera;
import net.minecraft.client.render.fog.FogRenderer;
import net.minecraft.client.world.ClientWorld;
import net.qeekers.client.sky.Skies;
import org.joml.Vector4f;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Nebel in der Farbe des Horizonts, damit Landschaft und eigener Himmel zusammenpassen. */
@Mixin(FogRenderer.class)
public class FogRendererMixin {
    @Inject(method = "getFogColor", at = @At("RETURN"), cancellable = true)
    private void qeekers$fog(Camera camera, float tick, ClientWorld world, int distance, float darkness, CallbackInfoReturnable<Vector4f> cir) {
        Skies.Sky s = Skies.active(camera);
        if (s != null) cir.setReturnValue(new Vector4f(s.r(), s.g(), s.b(), 1f));
    }
}
