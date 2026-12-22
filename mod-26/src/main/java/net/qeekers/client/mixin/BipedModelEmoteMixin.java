package net.qeekers.client.mixin;

import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.qeekers.client.cosmetics.CosmeticsFeatureRenderer;
import net.qeekers.client.emotes.EmoteDefs;
import org.joml.Vector3f;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Spielt Emotes: überschreibt nach der normalen Animation die Winkel. Gilt auch für Rüstung und Cape, die eigene Modelle haben. */
@Mixin(HumanoidModel.class)
public abstract class BipedModelEmoteMixin {
    @Shadow @Final public ModelPart head;
    @Shadow @Final public ModelPart body;
    @Shadow @Final public ModelPart rightArm;
    @Shadow @Final public ModelPart leftArm;
    @Shadow @Final public ModelPart rightLeg;
    @Shadow @Final public ModelPart leftLeg;

    @Inject(method = "setupAnim(Lnet/minecraft/client/renderer/entity/state/HumanoidRenderState;)V", at = @At("TAIL"))
    private void qeekers$emote(HumanoidRenderState s, CallbackInfo ci) {
        if (!(s instanceof AvatarRenderState state)) return;
        float[][] p = CosmeticsFeatureRenderer.emote(state);
        if (p == null) return;
        ModelPart[] parts = {head, body, leftArm, rightArm, leftLeg, rightLeg};
        for (int i = 0; i < 6; i++) {
            ModelPart part = parts[i];
            part.xRot = (float) Math.toRadians(p[i][0]);
            part.yRot = (float) Math.toRadians(-p[i][1]);
            part.zRot = (float) Math.toRadians(-p[i][2]);
            Vector3f v = EmoteDefs.shift(p, i);
            part.x += v.x; part.y += v.y; part.z += v.z;
        }
    }
}
