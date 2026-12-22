package net.qeekers.client.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.layers.WingsLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import net.qeekers.client.cosmetics.CosmeticsManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Trägt der Spieler Qeekers-Flügel, wird die echte Elytra nicht zusätzlich gezeichnet (fliegen geht normal). */
@Mixin(WingsLayer.class)
public class ElytraFeatureRendererMixin {
    @Inject(method = "submit(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/client/renderer/SubmitNodeCollector;ILnet/minecraft/client/renderer/entity/state/HumanoidRenderState;FF)V", at = @At("HEAD"), cancellable = true)
    private void qeekers$hide(PoseStack m, SubmitNodeCollector q, int light, HumanoidRenderState s, float a, float b, CallbackInfo ci) {
        if (!(s instanceof AvatarRenderState st)) return;
        AbstractClientPlayer p = CosmeticsFeatureRenderer.player(st);
        if (p != null && CosmeticsManager.hidesElytra(p.getUUID(), st.isFallFlying)) ci.cancel();
    }
}
