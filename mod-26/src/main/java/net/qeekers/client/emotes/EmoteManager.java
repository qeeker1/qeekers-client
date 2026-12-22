package net.qeekers.client.emotes;

import net.qeekers.client.Mc;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.CameraType;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.network.protocol.common.ServerboundCustomPayloadPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.player.Player;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** Wer gerade welches Emote spielt, Emote-Rad (Taste B), Kamera beim eigenen Emote. */
public final class EmoteManager {
    public record Active(EmoteDefs.Emote emote, long start, float[] memo) {
        Active(EmoteDefs.Emote emote, long start) { this(emote, start, new float[]{Float.NaN, 0}); }
        public float time() { return (System.nanoTime() - start) / 1e9f; }

        /** Gleiche Zeit für alle Teile desselben Bildes (age = Alter des Spielers im Bild), sonst verrutschen Overlay und Rüstung. */
        public float[][] pose(float age) {
            if (memo[0] != age) { memo[0] = age; memo[1] = time(); }
            return EmoteDefs.pose(emote, memo[1]);
        }
    }

    private static final Map<UUID, Active> ACTIVE = new ConcurrentHashMap<>();
    private static final Map<UUID, Float> LAST_T = new ConcurrentHashMap<>(); // bis wohin die Sounds schon gespielt sind
    private record Playing(SoundInstance sound, long start) {}
    private static final Map<UUID, Playing> MUSIC = new ConcurrentHashMap<>();
    private static final List<String> WHEEL = new ArrayList<>();
    private static CameraType before = null;
    private static double sx, sz;
    private static boolean keyWasDown = false;

    public static List<String> wheel() { return WHEEL; }

    /** config/qeekers-emotes.json – schreibt der Launcher beim Spielstart. */
    public static void loadWheel() {
        WHEEL.clear();
        try {
            Path p = FabricLoader.getInstance().getConfigDir().resolve("qeekers-emotes.json");
            if (Files.exists(p)) {
                JsonObject o = JsonParser.parseString(Files.readString(p)).getAsJsonObject();
                JsonArray a = o.getAsJsonArray("wheel");
                for (int i = 0; i < a.size() && i < 8; i++) WHEEL.add(a.get(i).getAsString());
            }
        } catch (Exception e) { System.err.println("[Qeekers] Emote-Rad: " + e); }
        while (WHEEL.size() < 8) WHEEL.add("");
        if (WHEEL.stream().allMatch(String::isEmpty)) { WHEEL.set(0, "wave"); WHEEL.set(1, "clap"); WHEEL.set(2, "point"); WHEEL.set(3, "salute"); WHEEL.set(4, "tpose"); }
    }

    public static Active get(UUID uuid) {
        Active a = ACTIVE.get(uuid);
        if (a == null) return null;
        if (!a.emote().loop() && a.time() > a.emote().duration()) { ACTIVE.remove(uuid); return null; }
        if (a.emote().loop() && a.time() > 30f) { ACTIVE.remove(uuid); return null; }   // Schleifen enden nach 30 s
        return a;
    }

    /** Vom Server-Plugin weitergeleitet. */
    public static void remote(UUID uuid, String id) {
        EmoteDefs.Emote e = EmoteDefs.get(id);
        if (e == null) ACTIVE.remove(uuid); else ACTIVE.put(uuid, new Active(e, System.nanoTime()));
    }

    /** Eigenes Emote starten (aus dem Rad). */
    public static void playLocal(String id) {
        Minecraft mc = Minecraft.getInstance();
        EmoteDefs.Emote e = EmoteDefs.get(id);
        if (mc.player == null || e == null) return;
        ACTIVE.put(mc.player.getUUID(), new Active(e, System.nanoTime()));
        if (before == null) before = mc.options.getCameraType();
        mc.options.setCameraType(CameraType.THIRD_PERSON_FRONT);
        sx = mc.player.getX(); sz = mc.player.getZ();
        send(id);
    }

    public static void stopLocal() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player != null && ACTIVE.remove(mc.player.getUUID()) != null) send("");
        if (before != null) { mc.options.setCameraType(before); before = null; }
    }

    private static void send(String id) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.getConnection() == null || mc.player == null) return;
        try { mc.getConnection().send(new ServerboundCustomPayloadPacket(new EmotePayload(mc.player.getUUID(), id))); }
        catch (Exception ignored) { }
    }

    public static void registerChannel() {
        Minecraft mc = Minecraft.getInstance();
        if (mc.getConnection() == null) return;
        try { mc.getConnection().send(new ServerboundCustomPayloadPacket(new EmotePayload.Register())); }
        catch (Exception ignored) { }
    }

    /** Jeden Tick: Taste B öffnet das Rad; Bewegen beendet das eigene Emote. */
    public static void tick(Minecraft mc) {
        if (mc.player == null) return;
        boolean down = Mc.key(InputConstants.KEY_B);
        if (down && !keyWasDown && Mc.screen() == null) Mc.screen(new EmoteWheelScreen());
        keyWasDown = down;
        sounds(mc);
        Active own = ACTIVE.get(mc.player.getUUID());
        if (own == null && before != null) { mc.options.setCameraType(before); before = null; }
        if (own != null) {
            boolean moved = Math.abs(mc.player.getX() - sx) > 0.15 || Math.abs(mc.player.getZ() - sz) > 0.15 || mc.options.keyJump.isDown();
            if (moved || get(mc.player.getUUID()) == null) stopLocal();
        }
    }

    /** Spielt die Sounds der laufenden Emotes genau zur Bewegung ab – an der Stelle des Spielers. */
    private static void sounds(Minecraft mc) {
        if (mc.level == null) return;
        LAST_T.keySet().removeIf((u) -> !ACTIVE.containsKey(u));
        // Musik endet sofort, wenn das Emote endet oder gewechselt wird
        MUSIC.entrySet().removeIf((m) -> {
            Active a = get(m.getKey());
            if (a != null && a.start() == m.getValue().start()) return false;
            mc.getSoundManager().stop(m.getValue().sound());
            return true;
        });
        for (Map.Entry<UUID, Active> en : ACTIVE.entrySet()) {
            Active a = en.getValue();
            List<EmoteDefs.Cue> cues = a.emote().sounds();
            if (cues.isEmpty()) continue;
            float now = a.time(), prev = LAST_T.getOrDefault(en.getKey(), -0.001f);
            LAST_T.put(en.getKey(), now);
            if (now <= prev) continue;
            Player p = mc.level.getPlayerByUUID(en.getKey());
            if (p == null) continue;
            float dur = a.emote().duration();
            for (EmoteDefs.Cue c : cues) {
                boolean hit;
                if (a.emote().loop()) {
                    double k = Math.floor((now - c.t()) / dur);  // letzter Durchgang, in dem der Cue lag
                    double at = c.t() + k * dur;
                    hit = at > prev && at <= now && at >= 0;
                } else hit = c.t() > prev && c.t() <= now;
                if (!hit) continue;
                boolean music = c.sound().startsWith("m-");
                SoundInstance si = new SimpleSoundInstance(Identifier.fromNamespaceAndPath("qeekers", "emote." + c.sound()),
                        SoundSource.PLAYERS, 0.7f, 1f, SoundInstance.createUnseededRandom(), false, 0, SoundInstance.Attenuation.LINEAR,
                        p.getX(), p.getY() + 1, p.getZ(), false);
                mc.getSoundManager().play(si);
                if (music) MUSIC.put(en.getKey(), new Playing(si, a.start()));
            }
        }
    }

    private EmoteManager() {}
}
