package net.qeekers.client.mixin;

import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.network.protocol.game.ClientboundLoginPacket;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.emotes.EmoteNet;
import net.qeekers.client.emotes.EmotePayload;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(ClientPacketListener.class)
public class ClientPlayNetworkHandlerMixin {
    @Inject(method = "handleLogin", at = @At("TAIL"))
    private void qeekers$join(ClientboundLoginPacket packet, CallbackInfo ci) {
        EmoteManager.loadWheel();
        if (!EmoteNet.FABRIC) EmoteManager.registerChannel();
    }

    @Inject(method = "handleCustomPayload(Lnet/minecraft/network/protocol/common/custom/CustomPacketPayload;)V", at = @At("HEAD"), cancellable = true)
    private void qeekers$payload(CustomPacketPayload payload, CallbackInfo ci) {
        if (payload instanceof EmotePayload e) { if (e.player() != null) EmoteManager.remote(e.player(), e.emote()); ci.cancel(); }
        else if (payload instanceof EmotePayload.Register) ci.cancel();
    }
}
