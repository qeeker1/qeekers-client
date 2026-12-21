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
import java.util.Arrays;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Lädt Capes vom Qeekers-Server und hält sie als Texturen vor.
 * Animierte Capes: Einzelbilder (Breite x Breite/2) untereinander, 100 ms pro Bild.
 * getCape() wird jeden Frame aufgerufen und blockiert nie.
 */
public final class CapeManager {
    private static final long REFRESH_MS = 5 * 60 * 1000;
    private static final long FRAME_MS = 100;
    private static final HttpClient HTTP = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(5)).followRedirects(HttpClient.Redirect.NORMAL).build();

    private static final class Entry {
        volatile Identifier[] frames; // null = kein Cape
        volatile long checkedAt;
        volatile boolean loading;
        volatile int hash;
    }

    private static final Map<UUID, Entry> CACHE = new ConcurrentHashMap<>();

    private CapeManager() {}

    /** Beim nächsten Bild neu vom Server holen. */
    public static void refresh(UUID uuid) { Entry e = CACHE.get(uuid); if (e != null) e.checkedAt = 0; }

    public static Identifier getCape(UUID uuid) {
        Entry e = CACHE.computeIfAbsent(uuid, u -> new Entry());
        if (!e.loading && System.currentTimeMillis() - e.checkedAt > REFRESH_MS) {
            e.loading = true;
            fetch(uuid, e);
        }
        Identifier[] f = e.frames;
        if (f == null || f.length == 0) return null;
        return f.length == 1 ? f[0] : f[(int) ((System.currentTimeMillis() / FRAME_MS) % f.length)];
    }

    private static void fetch(UUID uuid, Entry e) {
        String id = uuid.toString().replace("-", "");
        HttpRequest req = HttpRequest.newBuilder(URI.create(QeekersClient.capeApi() + "/capes/" + id + ".png"))
                .timeout(Duration.ofSeconds(10)).header("User-Agent", "QeekersClient/2.0").GET().build();

        HTTP.sendAsync(req, HttpResponse.BodyHandlers.ofByteArray()).whenComplete((res, err) -> {
            e.checkedAt = System.currentTimeMillis();
            if (err != null || res.statusCode() != 200) {
                if (res != null && res.statusCode() == 404) e.frames = null;
                e.loading = false;
                return;
            }
            byte[] data = res.body();
            int hash = Arrays.hashCode(data);
            if (e.frames != null && hash == e.hash) { e.loading = false; return; }
            e.hash = hash;
            // Texturen dürfen nur im Render-Thread registriert werden
            MinecraftClient.getInstance().execute(() -> {
                try {
                    NativeImage img = NativeImage.read(new ByteArrayInputStream(data));
                    e.frames = register(id, img);
                } catch (Exception ex) {
                    QeekersClient.LOGGER.warn("Cape für {} konnte nicht geladen werden: {}", id, ex.getMessage());
                } finally {
                    e.loading = false;
                }
            });
        });
    }

    private static Identifier[] register(String id, NativeImage img) {
        int w = img.getWidth(), h = img.getHeight(), fh = w / 2;
        var tm = MinecraftClient.getInstance().getTextureManager();
        if (h > fh && fh > 0 && h % fh == 0) { // animiert
            int n = Math.min(h / fh, 64);
            Identifier[] frames = new Identifier[n];
            for (int i = 0; i < n; i++) {
                NativeImage frame = new NativeImage(w, fh, true);
                for (int y = 0; y < fh; y++) for (int x = 0; x < w; x++) frame.setColor(x, y, img.getColor(x, i * fh + y));
                frames[i] = new Identifier(QeekersClient.MOD_ID, "capes/" + id + "/" + i);
                tm.registerTexture(frames[i], smooth(new NativeImageBackedTexture(frame), w));
            }
            img.close();
            return frames;
        }
        Identifier tex = new Identifier(QeekersClient.MOD_ID, "capes/" + id);
        tm.registerTexture(tex, smooth(new NativeImageBackedTexture(normalize(img)), w));
        return new Identifier[]{tex};
    }

    /** HD-Capes weich filtern, damit Kanten nicht flimmern. */
    private static NativeImageBackedTexture smooth(NativeImageBackedTexture tex, int width) {
        if (width >= 128) tex.setFilter(true, false);
        return tex;
    }

    /** Wandelt OptiFine-Capes (46x22) ins Vanilla-Layout (64x32) um. */
    private static NativeImage normalize(NativeImage src) {
        int w = src.getWidth(), h = src.getHeight();
        if (h % 22 != 0 || w != (h / 22) * 46) return src;
        int scale = h / 22;
        NativeImage out = new NativeImage(64 * scale, 32 * scale, true);
        for (int x = 0; x < w; x++) for (int y = 0; y < h; y++) out.setColor(x, y, src.getColor(x, y));
        src.close();
        return out;
    }
}
