package net.qeekers.client.mixin;

import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.object.equipment.ElytraModel;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.qeekers.client.QeekersClient;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(ElytraModel.class)
public abstract class ElytraEntityModelMixin {
    @Shadow @Final private ModelPart leftWing;
    @Shadow @Final private ModelPart rightWing;

    @Inject(method = "setupAnim(Lnet/minecraft/client/renderer/entity/state/HumanoidRenderState;)V", at = @At("TAIL"))
    private void qeekers$thinElytra(HumanoidRenderState state, CallbackInfo ci) {
        float z = QeekersClient.thinCape() ? 0.15f : 1f;
        leftWing.zScale = z;
        rightWing.zScale = z;
    }
}
