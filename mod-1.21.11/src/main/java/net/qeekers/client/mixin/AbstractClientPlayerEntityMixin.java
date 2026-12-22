package net.qeekers.client.mixin;

import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.entity.player.SkinTextures;
import net.minecraft.util.AssetInfo;
import net.minecraft.util.Identifier;
import net.qeekers.client.CapeManager;
import net.qeekers.client.QeekersConfig;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Ersetzt Cape (und Elytra) eines Spielers, wenn er auf dem Qeekers-Server eins hat. */
@Mixin(AbstractClientPlayerEntity.class)
public abstract class AbstractClientPlayerEntityMixin {
    @Inject(method = "getSkin", at = @At("RETURN"), cancellable = true)
    private void qeekers$customCape(CallbackInfoReturnable<SkinTextures> cir) {
        if (!QeekersConfig.get().capes) return;
        Identifier cape = CapeManager.getCape(((AbstractClientPlayerEntity) (Object) this).getUuid());
        if (cape == null) return;
        AssetInfo.TextureAsset asset = new AssetInfo.TextureAssetInfo(cape, cape);
        SkinTextures o = cir.getReturnValue();
        cir.setReturnValue(new SkinTextures(o.body(), asset, asset, o.model(), o.secure()));
    }
}
