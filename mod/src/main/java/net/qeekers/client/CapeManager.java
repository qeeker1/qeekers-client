package net.qeekers.client;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.util.Identifier;

import java.io.ByteArrayInputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Lädt Capes vom Qeekers Cape-Server und hält sie als Texturen vor.
 * getCape() wird jeden Frame aufgerufen, darf also nie blockieren.
 */
public final class CapeManager {
    private static final long REFRESH_MS = 5 * 60 * 1000; // alle 5 Minuten neu prüfen

    private static final HttpClient HTTP = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(5))
            .followRedirects(HttpClient.Redirect.NORMAL)
            .build();

    private static final class Entry {
        volatile Identifier texture; // null = kein Cape
        volatile long checkedAt;
        volatile boolean loading;
        volatile int hash;
    }

    private static final Map<UUID, Entry> CACHE = new ConcurrentHashMap<>();

    private CapeManager() {}

    public static Identifier getCape(UUID uuid) {
        Entry e = CACHE.computeIfAbsent(uuid, u -> new Entry());
        if (!e.loading && System.currentTimeMillis() - e.checkedAt > REFRESH_MS) {
            e.loading = true;
            fetch(uuid, e);
        }
        return e.texture;
    }

    private static void fetch(UUID uuid, Entry e) {
        String id = uuid.toString().replace("-", "");
        HttpRequest req = HttpRequest.newBuilder(URI.create(QeekersClient.capeApi() + "/capes/" + id + ".png"))
                .timeout(Duration.ofSeconds(10))
                .header("User-Agent", "QeekersClient/1.0")
                .GET().build();

        HTTP.sendAsync(req, HttpResponse.BodyHandlers.ofByteArray()).whenComplete((res, err) -> {
            e.checkedAt = System.currentTimeMillis();
            if (err != null || res.statusCode() != 200) {
                if (res != null && res.statusCode() == 404) e.texture = null;
                e.loading = false;
                return;
            }
            byte[] data = res.body();
            int hash = java.util.Arrays.hashCode(data);
            if (e.texture != null && hash == e.hash) { e.loading = false; return; } // unverändert
            e.hash = hash;
            // Texturen dürfen nur im Render-Thread registriert werden
            MinecraftClient.getInstance().execute(() -> {
                try {
                    NativeImage img = normalize(NativeImage.read(new ByteArrayInputStream(data)));
                    Identifier tex = new Identifier(QeekersClient.MOD_ID, "capes/" + id);
                    MinecraftClient.getInstance().getTextureManager().registerTexture(tex, new NativeImageBackedTexture(img));
                    e.texture = tex;
                } catch (Exception ex) {
                    QeekersClient.LOGGER.warn("Cape für {} konnte nicht geladen werden: {}", id, ex.getMessage());
                } finally {
                    e.loading = false;
                }
            });
        });
    }

    /** Wandelt OptiFine-Capes (46x22) ins Vanilla-Layout (64x32) um. */
    private static NativeImage normalize(NativeImage src) {
        int w = src.getWidth(), h = src.getHeight();
        if (h % 22 != 0 || w != (h / 22) * 46) return src;
        int scale = h / 22;
        NativeImage out = new NativeImage(64 * scale, 32 * scale, true);
        for (int x = 0; x < w; x++) {
            for (int y = 0; y < h; y++) {
                out.setColor(x, y, src.getColor(x, y));
            }
        }
        src.close();
        return out;
    }
}
