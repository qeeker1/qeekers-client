package net.qeekers.client.mixin;

import net.minecraft.network.PacketByteBuf;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.network.packet.s2c.common.CustomPayloadS2CPacket;
import net.minecraft.util.Identifier;
import net.qeekers.client.emotes.EmotePayload;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Liest unseren Kanal qeekers:emote statt ihn als unbekannt zu verwerfen. */
@Mixin(CustomPayloadS2CPacket.class)
public class CustomPayloadReadMixin {
    @Inject(method = "readPayload", at = @At("HEAD"), cancellable = true)
    private static void qeekers$read(Identifier id, PacketByteBuf buf, CallbackInfoReturnable<CustomPayload> cir) {
        if (EmotePayload.ID.equals(id)) cir.setReturnValue(EmotePayload.read(buf));
    }
}
