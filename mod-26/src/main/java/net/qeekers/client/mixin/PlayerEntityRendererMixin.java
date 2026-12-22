package net.qeekers.client.mixin;

import net.qeekers.client.emotes.EmoteDefs;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Hängt den Cosmetics-Renderer an jeden Spieler-Renderer. */
@Mixin(AvatarRenderer.class)
public abstract class PlayerEntityRendererMixin extends LivingEntityRenderer<AbstractClientPlayer, AvatarRenderState, PlayerModel> {
    protected PlayerEntityRendererMixin(EntityRendererProvider.Context ctx, PlayerModel model, float shadowRadius) { super(ctx, model, shadowRadius); }

    @SuppressWarnings("unchecked")
    @Inject(method = "<init>", at = @At("TAIL"))
    private void qeekers$addCosmetics(EntityRendererProvider.Context ctx, boolean slim, CallbackInfo ci) {
        this.addLayer(new CosmeticsFeatureRenderer((RenderLayerParent<AvatarRenderState, PlayerModel>) (Object) this));
    }

    /** Emotes: ganze Figur bewegen (Sprung, Drehung, Gleiten, Salto). */
    @Inject(method = "setupRotations(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;Lcom/mojang/blaze3d/vertex/PoseStack;FF)V", at = @At("TAIL"))
    private void qeekers$emoteRoot(AvatarRenderState state, PoseStack matrices, float bodyYaw, float height, CallbackInfo ci) {
        float[][] p = CosmeticsFeatureRenderer.emote(state);
        if (p != null) EmoteDefs.root(p, v -> matrices.translate(v.x, v.y, v.z), q -> matrices.mulPose(q));
    }
}
