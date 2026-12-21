package net.qeekers.client.mixin;

import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.util.SkinTextures;
import net.minecraft.util.Identifier;
import net.qeekers.client.CapeManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Ersetzt Cape (und Elytra) eines Spielers, wenn er auf dem Qeekers Cape-Server eins hat.
 */
@Mixin(AbstractClientPlayerEntity.class)
public abstract class AbstractClientPlayerEntityMixin {

    @Inject(method = "getSkinTextures", at = @At("RETURN"), cancellable = true)
    private void qeekers$customCape(CallbackInfoReturnable<SkinTextures> cir) {
        if (!net.qeekers.client.QeekersConfig.get().capes) return;
        AbstractClientPlayerEntity self = (AbstractClientPlayerEntity) (Object) this;
        Identifier cape = CapeManager.getCape(self.getUuid());
        if (cape == null) return;

        SkinTextures o = cir.getReturnValue();
        cir.setReturnValue(new SkinTextures(o.texture(), o.textureUrl(), cape, cape, o.model(), o.secure()));
    }
}
