package net.qeekers.client.emotes;

import net.minecraft.network.PacketByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** Kanal qeekers:emote. Client -> Server: Emote-ID. Server -> Client: Spieler + Emote-ID. */
public record EmotePayload(UUID player, String emote) implements CustomPayload {
    public static final Id<EmotePayload> TYPE = new Id<>(Identifier.of("qeekers", "emote"));
    public static final PacketCodec<PacketByteBuf, EmotePayload> CODEC = CustomPayload.codecOf(
            (p, buf) -> buf.writeString(p.emote == null ? "" : p.emote, 64),
            EmotePayload::read);

    /** Vom Server kommt UUID + Text, vom Client (Einzelspieler-Server liest mit) nur der Text. */
    private static EmotePayload read(PacketByteBuf buf) {
        int n = buf.readableBytes(), i = buf.readerIndex();
        boolean mitSpieler = n >= 17 && buf.getByte(i + 16) == n - 17;
        return new EmotePayload(mitSpieler ? buf.readUuid() : null, buf.readString(64));
    }

    @Override public Id<EmotePayload> getId() { return TYPE; }

    /** minecraft:register – sagt dem Server, dass wir den Kanal verstehen (nur ohne Fabric API nötig). */
    public record Register() implements CustomPayload {
        public static final Id<Register> TYPE = new Id<>(Identifier.of("minecraft", "register"));
        public static final PacketCodec<PacketByteBuf, Register> CODEC = CustomPayload.codecOf(
                (p, buf) -> buf.writeBytes(EmotePayload.TYPE.id().toString().getBytes(StandardCharsets.UTF_8)),
                buf -> { buf.skipBytes(buf.readableBytes()); return new Register(); });
        @Override public Id<Register> getId() { return TYPE; }
    }
}
