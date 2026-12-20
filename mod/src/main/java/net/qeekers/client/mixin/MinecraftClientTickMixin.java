package net.qeekers.client.mixin;

import net.minecraft.client.MinecraftClient;
import net.qeekers.client.emotes.EmoteManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(MinecraftClient.class)
public class MinecraftClientTickMixin {
    @Inject(method = "tick", at = @At("TAIL"))
    private void qeekers$tick(CallbackInfo ci) {
        EmoteManager.tick((MinecraftClient) (Object) this);
    }
}
