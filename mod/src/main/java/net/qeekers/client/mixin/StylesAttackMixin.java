package net.qeekers.client.mixin;

import net.minecraft.client.network.ClientPlayerInteractionManager;
import net.minecraft.entity.Entity;
import net.minecraft.entity.player.PlayerEntity;
import net.qeekers.client.styles.Styles;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ClientPlayerInteractionManager.class)
public class StylesAttackMixin {
    @Inject(method = "attackEntity", at = @At("HEAD"))
    private void qeekers$attack(PlayerEntity player, Entity target, CallbackInfo ci) { Styles.attack(target); }
}
