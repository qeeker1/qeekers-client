package net.qeekers.client.cosmetics;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.qeekers.client.QeekersClient;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/** Fragt beim Qeekers-Server nach, welche Cosmetics ein Spieler angelegt hat. Blockiert nie. */
public final class CosmeticsManager {
    private static final long REFRESH_MS = 5 * 60 * 1000;
    private static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build();

    private static final class Entry {
        volatile List<String> ids = List.of();
        volatile Map<String, Float> adjust = Map.of(); // Höhe je Cosmetic in Pixeln (z. B. Brille höher/tiefer)
        volatile long checkedAt;
        volatile boolean loading;
    }

    private static final Map<UUID, Entry> CACHE = new ConcurrentHashMap<>();

    private CosmeticsManager() {}

    public static List<String> get(UUID uuid) {
        Entry e = CACHE.computeIfAbsent(uuid, u -> new Entry());
        if (!e.loading && System.currentTimeMillis() - e.checkedAt > REFRESH_MS) {
            e.loading = true;
            String id = uuid.toString().replace("-", "");
            HttpRequest req = HttpRequest.newBuilder(URI.create(QeekersClient.capeApi() + "/cosmetics/" + id + ".json"))
                    .timeout(Duration.ofSeconds(10)).header("User-Agent", "QeekersClient/1.0").GET().build();
            HTTP.sendAsync(req, HttpResponse.BodyHandlers.ofString()).whenComplete((res, err) -> {
                e.checkedAt = System.currentTimeMillis();
                e.loading = false;
                if (err != null || res == null) return;
                if (res.statusCode() == 404) { e.ids = List.of(); return; }
                if (res.statusCode() != 200) return;
                try {
                    JsonObject o = JsonParser.parseString(res.body()).getAsJsonObject();
                    List<String> ids = new ArrayList<>();
                    for (JsonElement el : o.getAsJsonArray("equipped")) ids.add(el.getAsString());
                    e.ids = List.copyOf(ids);
                    Map<String, Float> adj = new java.util.HashMap<>();
                    if (o.has("adjust") && o.get("adjust").isJsonObject())
                        for (Map.Entry<String, JsonElement> a : o.getAsJsonObject("adjust").entrySet())
                            adj.put(a.getKey(), Math.max(-4f, Math.min(4f, a.getValue().getAsFloat())));
                    e.adjust = Map.copyOf(adj);
                } catch (Exception ex) {
                    QeekersClient.LOGGER.debug("Cosmetics für {} unlesbar", id);
                }
            });
        }
        return e.ids;
    }

    /** Was wirklich gezeichnet wird: beachtet die Schalter aus dem Menü im Spiel. */
    public static List<String> visible(UUID uuid) {
        net.qeekers.client.QeekersConfig c = net.qeekers.client.QeekersConfig.get();
        boolean own = uuid.equals(net.minecraft.client.MinecraftClient.getInstance().getSession().getUuidOrNull());
        if (own ? !c.ownCosmetics : !c.otherCosmetics) return List.of();
        List<String> ids = get(uuid);
        if (!own || c.hidden.isEmpty()) return ids;
        return ids.stream().filter(i -> !c.hidden.contains(i)).toList();
    }

    /** Flügel ersetzen die Elytra ganz, Rucksäcke & Co. nur, solange man nicht fliegt. Sonst stecken beide ineinander. */
    public static boolean hidesElytra(UUID uuid, boolean flying) {
        for (String id : visible(uuid)) {
            CosmeticDefs.Def d = CosmeticDefs.get(id);
            if (d != null && ("wings".equals(d.slot()) || !flying && "back".equals(d.slot()))) return true;
        }
        return false;
    }

    /** Beim nächsten Bild neu vom Server holen. */
    public static void refresh(UUID uuid) { Entry e = CACHE.get(uuid); if (e != null) e.checkedAt = 0; }

    /** Höhenverschiebung eines Cosmetics für diesen Spieler (0 = Standard). */
    public static float adjust(UUID uuid, String id) {
        Entry e = CACHE.get(uuid);
        if (e == null) return 0f;
        Float v = e.adjust.get(id);
        return v == null ? 0f : v;
    }
}
