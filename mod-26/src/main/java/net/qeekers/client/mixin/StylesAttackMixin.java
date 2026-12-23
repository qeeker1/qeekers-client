package net.qeekers.client.mixin;

import net.minecraft.client.multiplayer.MultiPlayerGameMode;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.qeekers.client.styles.Styles;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(MultiPlayerGameMode.class)
public class StylesAttackMixin {
    @Inject(method = "attack", at = @At("HEAD"))
    private void qeekers$attack(Player player, Entity target, CallbackInfo ci) { Styles.attack(target); }
}
