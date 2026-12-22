package net.qeekers.client.mixin;

import net.minecraft.network.codec.PacketCodec;
import net.minecraft.util.Identifier;
import net.qeekers.client.emotes.EmoteNet;
import net.qeekers.client.emotes.EmotePayload;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

/** Macht unseren Kanal bekannt. Ist Fabric API installiert, übernimmt die das (siehe EmoteNet). */
@Mixin(targets = "net.minecraft.network.packet.CustomPayload$1")
public class CustomPayloadCodecMixin {
    @Inject(method = "getCodec", at = @At("HEAD"), cancellable = true)
    private void qeekers$codec(Identifier id, CallbackInfoReturnable<PacketCodec<?, ?>> cir) {
        if (EmoteNet.FABRIC) return;
        if (EmotePayload.TYPE.id().equals(id)) cir.setReturnValue(EmotePayload.CODEC);
        else if (EmotePayload.Register.TYPE.id().equals(id)) cir.setReturnValue(EmotePayload.Register.CODEC);
    }
}
