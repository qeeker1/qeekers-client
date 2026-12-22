package net.qeekers.client.emotes;

import java.nio.charset.StandardCharsets;
import java.util.UUID;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;

/** Kanal qeekers:emote. Client -> Server: Emote-ID. Server -> Client: Spieler + Emote-ID. */
public record EmotePayload(UUID player, String emote) implements CustomPacketPayload {
    public static final Type<EmotePayload> TYPE = new Type<>(Identifier.fromNamespaceAndPath("qeekers", "emote"));
    public static final StreamCodec<FriendlyByteBuf, EmotePayload> CODEC = CustomPacketPayload.codec(
            (p, buf) -> buf.writeUtf(p.emote == null ? "" : p.emote, 64),
            EmotePayload::read);

    /** Vom Server kommt UUID + Text, vom Client (Einzelspieler-Server liest mit) nur der Text. */
    private static EmotePayload read(FriendlyByteBuf buf) {
        int n = buf.readableBytes(), i = buf.readerIndex();
        boolean mitSpieler = n >= 17 && buf.getByte(i + 16) == n - 17;
        return new EmotePayload(mitSpieler ? buf.readUUID() : null, buf.readUtf(64));
    }

    @Override public Type<EmotePayload> type() { return TYPE; }

    /** minecraft:register – sagt dem Server, dass wir den Kanal verstehen (nur ohne Fabric API nötig). */
    public record Register() implements CustomPacketPayload {
        public static final Type<Register> TYPE = new Type<>(Identifier.fromNamespaceAndPath("minecraft", "register"));
        public static final StreamCodec<FriendlyByteBuf, Register> CODEC = CustomPacketPayload.codec(
                (p, buf) -> buf.writeBytes(EmotePayload.TYPE.id().toString().getBytes(StandardCharsets.UTF_8)),
                buf -> { buf.skipBytes(buf.readableBytes()); return new Register(); });
        @Override public Type<Register> type() { return TYPE; }
    }
}
