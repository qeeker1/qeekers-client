package net.qeekers.emotes;

import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.plugin.messaging.PluginMessageListener;

import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Pattern;

/**
 * Kanal qeekers:emote
 *   Client -> Server: String (VarInt-Länge + UTF-8) = Emote-ID, "" = stoppen
 *   Server -> Client: UUID (2x long) + String = wer welches Emote spielt
 * Weitergeleitet an alle Spieler in derselben Welt im Umkreis von 64 Blöcken, die den Kanal registriert haben (= Qeekers Client).
 */
public final class QeekersEmotes extends JavaPlugin implements PluginMessageListener {
    public static final String CHANNEL = "qeekers:emote";
    private static final Pattern VALID = Pattern.compile("[a-z0-9_-]{0,40}");
    private final Map<UUID, Long> last = new HashMap<>();

    @Override
    public void onEnable() {
        getServer().getMessenger().registerIncomingPluginChannel(this, CHANNEL, this);
        getServer().getMessenger().registerOutgoingPluginChannel(this, CHANNEL);
        getLogger().info("Qeekers Emotes aktiv");
    }

    @Override
    public void onDisable() {
        getServer().getMessenger().unregisterIncomingPluginChannel(this);
        getServer().getMessenger().unregisterOutgoingPluginChannel(this);
    }

    @Override
    public void onPluginMessageReceived(String channel, Player player, byte[] message) {
        if (!CHANNEL.equals(channel)) return;
        long now = System.currentTimeMillis();
        Long prev = last.get(player.getUniqueId());
        if (prev != null && now - prev < 300) return;          // höchstens ~3 Emotes pro Sekunde
        last.put(player.getUniqueId(), now);
        String id;
        try { id = readString(ByteBuffer.wrap(message)); } catch (Exception e) { return; }
        if (!VALID.matcher(id).matches()) return;
        byte[] out = encode(player.getUniqueId(), id);
        for (Player other : player.getWorld().getPlayers()) {
            if (other.equals(player)) continue;
            if (other.getLocation().distanceSquared(player.getLocation()) > 64 * 64) continue;
            other.sendPluginMessage(this, CHANNEL, out);
        }
    }

    private static byte[] encode(UUID uuid, String id) {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        ByteBuffer b = ByteBuffer.allocate(16);
        b.putLong(uuid.getMostSignificantBits()).putLong(uuid.getLeastSignificantBits());
        bo.writeBytes(b.array());
        byte[] s = id.getBytes(StandardCharsets.UTF_8);
        int v = s.length;
        while ((v & ~0x7F) != 0) { bo.write((v & 0x7F) | 0x80); v >>>= 7; }
        bo.write(v);
        bo.writeBytes(s);
        return bo.toByteArray();
    }

    private static String readString(ByteBuffer buf) {
        int len = 0, shift = 0, b;
        do { b = buf.get(); len |= (b & 0x7F) << shift; shift += 7; } while ((b & 0x80) != 0 && shift < 35);
        if (len < 0 || len > 256 || len > buf.remaining()) throw new IllegalArgumentException();
        byte[] s = new byte[len];
        buf.get(s);
        return new String(s, StandardCharsets.UTF_8);
    }
}
