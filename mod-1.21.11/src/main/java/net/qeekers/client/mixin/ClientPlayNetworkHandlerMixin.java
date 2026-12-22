package net.qeekers.client.mixin;

import net.minecraft.client.network.ClientPlayNetworkHandler;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.network.packet.s2c.play.GameJoinS2CPacket;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.emotes.EmoteNet;
import net.qeekers.client.emotes.EmotePayload;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(ClientPlayNetworkHandler.class)
public class ClientPlayNetworkHandlerMixin {
    @Inject(method = "onGameJoin", at = @At("TAIL"))
    private void qeekers$join(GameJoinS2CPacket packet, CallbackInfo ci) {
        EmoteManager.loadWheel();
        if (!EmoteNet.FABRIC) EmoteManager.registerChannel();
    }

    @Inject(method = "onCustomPayload(Lnet/minecraft/network/packet/CustomPayload;)V", at = @At("HEAD"), cancellable = true)
    private void qeekers$payload(CustomPayload payload, CallbackInfo ci) {
        if (payload instanceof EmotePayload e) { if (e.player() != null) EmoteManager.remote(e.player(), e.emote()); ci.cancel(); }
        else if (payload instanceof EmotePayload.Register) ci.cancel();
    }
}
