package net.qeekers.client.mixin;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.entity.model.PlayerCapeModel;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.qeekers.client.QeekersClient;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Macht Capes blattdünn (statt 1 Pixel dick) – abschaltbar im Launcher. */
@Mixin(PlayerCapeModel.class)
public abstract class PlayerCapeModelMixin {
    @Shadow @Final private ModelPart cape;

    @Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/PlayerEntityRenderState;)V", at = @At("TAIL"))
    private void qeekers$thinCape(PlayerEntityRenderState state, CallbackInfo ci) { cape.zScale = QeekersClient.thinCape() ? 0.12f : 1f; }
}
