package net.qeekers.client.emotes;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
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
    public record Active(EmoteDefs.Emote emote, long start) {
        public float time() { return (System.nanoTime() - start) / 1e9f; }
    }

    private static final Map<UUID, Active> ACTIVE = new ConcurrentHashMap<>();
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
        Active own = ACTIVE.get(mc.player.getUuid());
        if (own == null && before != null) { mc.options.setPerspective(before); before = null; }
        if (own != null) {
            boolean moved = Math.abs(mc.player.getX() - sx) > 0.15 || Math.abs(mc.player.getZ() - sz) > 0.15 || mc.options.jumpKey.isPressed();
            if (moved || get(mc.player.getUuid()) == null) stopLocal();
        }
    }

    private EmoteManager() {}
}
