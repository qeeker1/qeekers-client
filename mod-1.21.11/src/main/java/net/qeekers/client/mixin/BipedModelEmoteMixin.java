package net.qeekers.client.mixin;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.client.render.entity.state.PlayerEntityRenderState;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import net.qeekers.client.emotes.EmoteDefs;
import org.joml.Vector3f;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Spielt Emotes: überschreibt nach der normalen Animation die Winkel. Gilt auch für Rüstung und Cape, die eigene Modelle haben. */
@Mixin(BipedEntityModel.class)
public abstract class BipedModelEmoteMixin {
    @Shadow @Final public ModelPart head;
    @Shadow @Final public ModelPart body;
    @Shadow @Final public ModelPart rightArm;
    @Shadow @Final public ModelPart leftArm;
    @Shadow @Final public ModelPart rightLeg;
    @Shadow @Final public ModelPart leftLeg;

    @Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
    private void qeekers$emote(BipedEntityRenderState s, CallbackInfo ci) {
        if (!(s instanceof PlayerEntityRenderState state)) return;
        float[][] p = CosmeticsFeatureRenderer.emote(state);
        if (p == null) return;
        ModelPart[] parts = {head, body, leftArm, rightArm, leftLeg, rightLeg};
        for (int i = 0; i < 6; i++) {
            ModelPart part = parts[i];
            part.pitch = (float) Math.toRadians(p[i][0]);
            part.yaw = (float) Math.toRadians(-p[i][1]);
            part.roll = (float) Math.toRadians(-p[i][2]);
            Vector3f v = EmoteDefs.shift(p, i);
            part.originX += v.x; part.originY += v.y; part.originZ += v.z;
        }
    }
}
