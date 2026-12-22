package net.qeekers.client.mixin;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.entity.model.ElytraEntityModel;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.qeekers.client.QeekersClient;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(ElytraEntityModel.class)
public abstract class ElytraEntityModelMixin {
    @Shadow @Final private ModelPart leftWing;
    @Shadow @Final private ModelPart rightWing;

    @Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
    private void qeekers$thinElytra(BipedEntityRenderState state, CallbackInfo ci) {
        float z = QeekersClient.thinCape() ? 0.15f : 1f;
        leftWing.zScale = z;
        rightWing.zScale = z;
    }
}
