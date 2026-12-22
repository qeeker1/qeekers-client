package net.qeekers.client.mixin;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.entity.LivingEntity;
import net.qeekers.client.emotes.EmoteDefs;
import net.qeekers.client.emotes.EmoteManager;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Spielt Emotes: überschreibt nach der normalen Animation die Winkel von Kopf, Körper, Armen und Beinen. */
@Mixin(PlayerEntityModel.class)
public abstract class PlayerEntityModelEmoteMixin<T extends LivingEntity> extends BipedEntityModel<T> {
    @Shadow @Final public ModelPart leftSleeve;
    @Shadow @Final public ModelPart rightSleeve;
    @Shadow @Final public ModelPart leftPants;
    @Shadow @Final public ModelPart rightPants;
    @Shadow @Final public ModelPart jacket;

    protected PlayerEntityModelEmoteMixin(ModelPart root) { super(root); }

    @Inject(method = "setAngles(Lnet/minecraft/entity/LivingEntity;FFFFF)V", at = @At("TAIL"))
    private void qeekers$emote(T entity, float limbAngle, float limbDistance, float age, float headYaw, float headPitch, CallbackInfo ci) {
        leftLeg.pivotX = 1.9f; rightLeg.pivotX = -1.9f; leftPants.pivotX = 1.9f; rightPants.pivotX = -1.9f; // setzt Minecraft nicht selbst zurück
        if (!(entity instanceof AbstractClientPlayerEntity player)) return;
        EmoteManager.Active a = EmoteManager.get(player.getUuid());
        if (a == null) return;
        float[][] p = a.pose(age);
        ModelPart[] parts = {head, body, leftArm, rightArm, leftLeg, rightLeg};
        for (int i = 0; i < 6; i++) {
            ModelPart part = parts[i];
            // gleiche Reihenfolge wie Minecraft (ZYX); y/z-Achse im Modell gespiegelt
            part.pitch = (float) Math.toRadians(p[i][0]);
            part.yaw = (float) Math.toRadians(-p[i][1]);
            part.roll = (float) Math.toRadians(-p[i][2]);
            org.joml.Vector3f v = EmoteDefs.shift(p, i);
            part.pivotX += v.x; part.pivotY += v.y; part.pivotZ += v.z;
        }
        hat.copyTransform(head);
        jacket.copyTransform(body);
        leftSleeve.copyTransform(leftArm);
        rightSleeve.copyTransform(rightArm);
        leftPants.copyTransform(leftLeg);
        rightPants.copyTransform(rightLeg);
    }
}
