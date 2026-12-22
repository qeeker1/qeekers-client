package net.qeekers.client.emotes;

import net.fabricmc.loader.api.FabricLoader;

/** Mit Fabric API laufen eigene Kanäle über deren Verzeichnis, ohne sie über unseren Mixin. */
public final class EmoteNet {
    public static final boolean FABRIC = FabricLoader.getInstance().isModLoaded("fabric-networking-api-v1");

    private EmoteNet() {}

    public static void init() { if (FABRIC) Fabric.init(); }

    private static final class Fabric { // eigene Klasse, damit ohne Fabric API nichts davon geladen wird
        static void init() {
            net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry.clientboundPlay().register(EmotePayload.TYPE, EmotePayload.CODEC);
            net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry.serverboundPlay().register(EmotePayload.TYPE, EmotePayload.CODEC);
            net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking.registerGlobalReceiver(EmotePayload.TYPE,
                    (p, ctx) -> { if (p.player() != null) ctx.client().execute(() -> EmoteManager.remote(p.player(), p.emote())); });
        }
    }
}
