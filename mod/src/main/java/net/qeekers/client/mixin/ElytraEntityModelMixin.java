package net.qeekers.client.mixin;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.entity.model.ElytraEntityModel;
import net.minecraft.entity.LivingEntity;
import net.qeekers.client.QeekersClient;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Macht die Elytra-Flügel hauchdünn (statt 2 Pixel dick) – zusammen mit der Einstellung „Blattdünne Capes“. */
@Mixin(ElytraEntityModel.class)
public abstract class ElytraEntityModelMixin<T extends LivingEntity> {
    @Shadow @Final private ModelPart leftWing;
    @Shadow @Final private ModelPart rightWing;

    @Inject(method = "setAngles(Lnet/minecraft/entity/LivingEntity;FFFFF)V", at = @At("TAIL"))
    private void qeekers$thinElytra(T entity, float limbAngle, float limbDistance, float animationProgress, float headYaw, float headPitch, CallbackInfo ci) {
        float z = QeekersClient.thinCape() ? 0.15f : 1f;
        leftWing.zScale = z;
        rightWing.zScale = z;
    }
}
