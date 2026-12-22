package net.qeekers.client.mixin;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import net.qeekers.client.emotes.EmoteDefs;
import net.qeekers.client.emotes.EmoteManager;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Spielt Emotes: überschreibt nach der normalen Animation die Winkel. Ärmel, Hosen und Hut hängen hier schon am Körperteil. */
@Mixin(PlayerEntityModel.class)
public abstract class PlayerEntityModelEmoteMixin extends BipedEntityModel<PlayerEntityRenderState> {
    protected PlayerEntityModelEmoteMixin(ModelPart root) { super(root); }

    @Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/PlayerEntityRenderState;)V", at = @At("TAIL"))
    private void qeekers$emote(PlayerEntityRenderState state, CallbackInfo ci) {
        AbstractClientPlayerEntity player = CosmeticsFeatureRenderer.player(state);
        if (player == null) return;
        EmoteManager.Active a = EmoteManager.get(player.getUuid());
        if (a == null) return;
        float[][] p = EmoteDefs.pose(a.emote(), a.time());
        ModelPart[] parts = {head, body, leftArm, rightArm, leftLeg, rightLeg};
        float dy = -p[6][0];   // Launcher: y hoch; Modell: y runter
        for (int i = 0; i < 6; i++) {
            ModelPart part = parts[i];
            part.pitch = (float) Math.toRadians(p[i][0]);
            part.yaw = (float) Math.toRadians(-p[i][1]);
            part.roll = (float) Math.toRadians(-p[i][2]);
            part.originY += dy;
        }
        if (p[4][0] < -60 && p[5][0] < -60) { leftLeg.originZ = 0; rightLeg.originZ = 0; }   // Sitzen
    }
}
