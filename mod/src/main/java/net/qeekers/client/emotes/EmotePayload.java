package net.qeekers.client.emotes;

import net.minecraft.network.PacketByteBuf;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import java.util.UUID;

/**
 * Kanal qeekers:emote.
 * Client -> Server: String emoteId ("" = stoppen).
 * Server -> Client: UUID spieler, String emoteId (das Server-Plugin leitet weiter).
 */
public record EmotePayload(UUID player, String emote) implements CustomPayload {
    public static final Identifier ID = new Identifier("qeekers", "emote");

    public static EmotePayload read(PacketByteBuf buf) {
        UUID uuid = buf.readUuid();
        String id = buf.readString(64);
        return new EmotePayload(uuid, id);
    }

    @Override
    public void write(PacketByteBuf buf) {
        buf.writeString(emote == null ? "" : emote, 64);   // vom Client nur die Emote-ID
    }

    @Override
    public Identifier id() { return ID; }

    /** minecraft:register – sagt dem Server, dass wir den Kanal verstehen (sonst schickt Paper nichts). */
    public record Register() implements CustomPayload {
        public static final Identifier ID = new Identifier("minecraft", "register");
        @Override public void write(PacketByteBuf buf) { buf.writeBytes(EmotePayload.ID.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8)); }
        @Override public Identifier id() { return ID; }
    }
}
