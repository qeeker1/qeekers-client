package net.qeekers.client.mixin;

import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.feature.ElytraFeatureRenderer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import net.qeekers.client.cosmetics.CosmeticsManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Trägt der Spieler Qeekers-Flügel, wird die echte Elytra nicht zusätzlich gezeichnet (fliegen geht normal). */
@Mixin(ElytraFeatureRenderer.class)
public class ElytraFeatureRendererMixin {
    @Inject(method = "render(Lnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/command/OrderedRenderCommandQueue;ILnet/minecraft/client/render/entity/state/BipedEntityRenderState;FF)V", at = @At("HEAD"), cancellable = true)
    private void qeekers$hide(MatrixStack m, OrderedRenderCommandQueue q, int light, BipedEntityRenderState s, float a, float b, CallbackInfo ci) {
        if (!(s instanceof PlayerEntityRenderState st)) return;
        AbstractClientPlayerEntity p = CosmeticsFeatureRenderer.player(st);
        if (p != null && CosmeticsManager.hidesElytra(p.getUuid(), st.isGliding)) ci.cancel();
    }
}
