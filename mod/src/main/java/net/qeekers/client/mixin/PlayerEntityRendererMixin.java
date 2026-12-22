package net.qeekers.client.mixin;

import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.LivingEntityRenderer;
import net.minecraft.client.render.entity.PlayerEntityRenderer;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.util.math.MatrixStack;
import net.qeekers.client.emotes.EmoteDefs;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Hängt den Cosmetics-Renderer an jeden Spieler-Renderer. */
@Mixin(PlayerEntityRenderer.class)
public abstract class PlayerEntityRendererMixin extends LivingEntityRenderer<AbstractClientPlayerEntity, PlayerEntityModel<AbstractClientPlayerEntity>> {

    protected PlayerEntityRendererMixin(EntityRendererFactory.Context ctx, PlayerEntityModel<AbstractClientPlayerEntity> model, float shadowRadius) {
        super(ctx, model, shadowRadius);
    }

    @Inject(method = "<init>", at = @At("TAIL"))
    private void qeekers$addCosmetics(EntityRendererFactory.Context ctx, boolean slim, CallbackInfo ci) {
        this.addFeature(new CosmeticsFeatureRenderer((PlayerEntityRenderer) (Object) this));
    }

    /** Emotes: ganze Figur bewegen (Sprung, Drehung, Gleiten, Salto). */
    @Inject(method = "setupTransforms(Lnet/minecraft/client/network/AbstractClientPlayerEntity;Lnet/minecraft/client/util/math/MatrixStack;FFF)V", at = @At("TAIL"))
    private void qeekers$emoteRoot(AbstractClientPlayerEntity player, MatrixStack matrices, float age, float bodyYaw, float tickDelta, CallbackInfo ci) {
        EmoteManager.Active a = EmoteManager.get(player.getUuid());
        if (a != null) EmoteDefs.root(a.pose(age), v -> matrices.translate(v.x, v.y, v.z), matrices::multiply);
    }
}
