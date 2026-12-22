package net.qeekers.client.emotes;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.Identifier;
import net.minecraft.client.util.InputUtil;
import net.minecraft.network.packet.c2s.common.CustomPayloadC2SPacket;
import org.lwjgl.glfw.GLFW;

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
    private static Perspective before = null;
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
        MinecraftClient mc = MinecraftClient.getInstance();
        EmoteDefs.Emote e = EmoteDefs.get(id);
        if (mc.player == null || e == null) return;
        ACTIVE.put(mc.player.getUuid(), new Active(e, System.nanoTime()));
        if (before == null) before = mc.options.getPerspective();
        mc.options.setPerspective(Perspective.THIRD_PERSON_FRONT);
        sx = mc.player.getX(); sz = mc.player.getZ();
        send(id);
    }

    public static void stopLocal() {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.player != null && ACTIVE.remove(mc.player.getUuid()) != null) send("");
        if (before != null) { mc.options.setPerspective(before); before = null; }
    }

    private static void send(String id) {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.getNetworkHandler() == null || mc.player == null) return;
        try { mc.getNetworkHandler().sendPacket(new CustomPayloadC2SPacket(new EmotePayload(mc.player.getUuid(), id))); }
        catch (Exception ignored) { }
    }

    public static void registerChannel() {
        MinecraftClient mc = MinecraftClient.getInstance();
        if (mc.getNetworkHandler() == null) return;
        try { mc.getNetworkHandler().sendPacket(new CustomPayloadC2SPacket(new EmotePayload.Register())); }
        catch (Exception ignored) { }
    }

    /** Jeden Tick: Taste B öffnet das Rad; Bewegen beendet das eigene Emote. */
    public static void tick(MinecraftClient mc) {
        if (mc.player == null) return;
        boolean down = InputUtil.isKeyPressed(mc.getWindow().getHandle(), GLFW.GLFW_KEY_B);
        if (down && !keyWasDown && mc.currentScreen == null) mc.setScreen(new EmoteWheelScreen());
        keyWasDown = down;
        sounds(mc);
        Active own = ACTIVE.get(mc.player.getUuid());
        if (own == null && before != null) { mc.options.setPerspective(before); before = null; }
        if (own != null) {
            boolean moved = Math.abs(mc.player.getX() - sx) > 0.15 || Math.abs(mc.player.getZ() - sz) > 0.15 || mc.options.jumpKey.isPressed();
            if (moved || get(mc.player.getUuid()) == null) stopLocal();
        }
    }

    /** Spielt die Sounds der laufenden Emotes genau zur Bewegung ab – an der Stelle des Spielers. */
    private static void sounds(MinecraftClient mc) {
        if (mc.world == null) return;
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
            PlayerEntity p = mc.world.getPlayerByUuid(en.getKey());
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
                SoundInstance si = new PositionedSoundInstance(new Identifier("qeekers", "emote." + c.sound()),
                        SoundCategory.PLAYERS, 0.7f, 1f, SoundInstance.createRandom(), false, 0, SoundInstance.AttenuationType.LINEAR,
                        p.getX(), p.getY() + 1, p.getZ(), false);
                mc.getSoundManager().play(si);
                if (music) MUSIC.put(en.getKey(), new Playing(si, a.start()));
            }
        }
    }

    private EmoteManager() {}
}
