package net.qeekers.client;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import net.fabricmc.loader.api.FabricLoader;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.Set;

/** Einstellungen aus dem Menü im Spiel (config/qeekers-client.json). */
public final class QeekersConfig {
    public String sky = "";                 // leer = normaler Minecraft-Himmel
    public String menuSky = "sternennacht"; // Hintergrund im Startbildschirm
    public boolean menuMove = true;         // Hintergrund im Startbildschirm dreht sich langsam
    public boolean titleScreen = true;
    public boolean ownCosmetics = true, otherCosmetics = true, capes = true;
    public boolean hudFps = false, hudPing = false, hudCoords = false, hudClock = false;
    public boolean fast = false;            // Cosmetics einfacher zeichnen: weniger Leuchten, kürzere Sichtweite
    public Set<String> hidden = new HashSet<>();
    public java.util.Map<String, Integer> styles = new java.util.HashMap<>(); // Auswahl im Styles-Menü

    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
    private static QeekersConfig instance = new QeekersConfig();

    public static QeekersConfig get() { return instance; }

    private static Path file() { return FabricLoader.getInstance().getConfigDir().resolve("qeekers-client.json"); }

    public static void load() {
        try {
            if (Files.exists(file())) {
                QeekersConfig c = GSON.fromJson(Files.readString(file()), QeekersConfig.class);
                if (c != null) instance = c;
            }
        } catch (Exception e) { QeekersClient.LOGGER.warn("Einstellungen unlesbar, nehme Standard: {}", e.getMessage()); }
        if (instance.hidden == null) instance.hidden = new HashSet<>();
        if (instance.styles == null) instance.styles = new java.util.HashMap<>();
        if (instance.sky == null) instance.sky = "";
        if (instance.menuSky == null) instance.menuSky = "sternennacht";
    }

    public static void save() {
        try { Files.writeString(file(), GSON.toJson(instance)); }
        catch (Exception e) { QeekersClient.LOGGER.warn("Einstellungen nicht gespeichert: {}", e.getMessage()); }
    }
}
