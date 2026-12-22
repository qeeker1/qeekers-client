package net.qeekers.client;

import net.fabricmc.api.ClientModInitializer;
import net.qeekers.client.cosmetics.CosmeticDefs;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class QeekersClient implements ClientModInitializer {
    public static final String MOD_ID = "qeekers";
    public static final String NAME = "Qeekers Client";
    public static final Logger LOGGER = LoggerFactory.getLogger(NAME);

    /** Wird vom Launcher per -Dqeekers.capeApi=... gesetzt. */
    public static String capeApi() {
        String url = System.getProperty("qeekers.capeApi", "https://qeekers-api.qeekers.workers.dev");
        return url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
    }

    /** Wird vom Launcher per -Dqeekers.thinCape=true/false gesetzt (Standard: dünn). */
    public static boolean thinCape() {
        return !"false".equals(System.getProperty("qeekers.thinCape"));
    }

    @Override
    public void onInitializeClient() {
        QeekersConfig.load();
        CosmeticDefs.load();
        net.qeekers.client.sky.Skies.load();
        net.qeekers.client.emotes.EmoteDefs.load();
        net.qeekers.client.emotes.EmoteManager.loadWheel();
        net.qeekers.client.emotes.EmoteNet.init();
        LOGGER.info("{} geladen – Cape-Server: {}", NAME, capeApi());
    }
}
