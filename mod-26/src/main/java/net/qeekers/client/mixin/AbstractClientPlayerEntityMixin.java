package net.qeekers.client.mixin;

import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.core.ClientAsset;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.PlayerSkin;
import net.qeekers.client.CapeManager;
import net.qeekers.client.QeekersConfig;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Ersetzt Cape (und Elytra) eines Spielers, wenn er auf dem Qeekers-Server eins hat. */
@Mixin(AbstractClientPlayer.class)
public abstract class AbstractClientPlayerEntityMixin {
    @Inject(method = "getSkin", at = @At("RETURN"), cancellable = true)
    private void qeekers$customCape(CallbackInfoReturnable<PlayerSkin> cir) {
        if (!QeekersConfig.get().capes) return;
        Identifier cape = CapeManager.getCape(((AbstractClientPlayer) (Object) this).getUUID());
        if (cape == null) return;
        ClientAsset.Texture asset = new ClientAsset.ResourceTexture(cape, cape);
        PlayerSkin o = cir.getReturnValue();
        cir.setReturnValue(new PlayerSkin(o.body(), asset, asset, o.model(), o.secure()));
    }
}
