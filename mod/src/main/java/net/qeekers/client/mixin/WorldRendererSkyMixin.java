package net.qeekers.client.mixin;

import net.minecraft.client.render.Camera;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.qeekers.client.sky.Skies;
import org.joml.Matrix4f;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(WorldRenderer.class)
public class WorldRendererSkyMixin {
    @Inject(method = "renderSky(Lnet/minecraft/client/util/math/MatrixStack;Lorg/joml/Matrix4f;FLnet/minecraft/client/render/Camera;ZLjava/lang/Runnable;)V",
            at = @At("HEAD"), cancellable = true)
    private void qeekers$sky(MatrixStack matrices, Matrix4f projection, float tickDelta, Camera camera, boolean thickFog, Runnable fog, CallbackInfo ci) {
        if (thickFog) return;
        Skies.Sky sky = Skies.active(camera);
        if (sky == null) return;
        fog.run();
        Skies.draw(sky, matrices);
        ci.cancel();
    }
}
