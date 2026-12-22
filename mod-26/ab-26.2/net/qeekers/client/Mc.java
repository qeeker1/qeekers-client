package net.qeekers.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.textures.FilterMode;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.level.material.FogType;

/** Alles, was in jeder 26er-Version anders heißt. Der Rest der Mod benutzt nur diese Klasse. */
public final class Mc {
    private Mc() {}
    private static Minecraft mc() { return Minecraft.getInstance(); }
    public static void screen(Screen s) { mc().gui.setScreen(s); }
    public static Screen screen() { return mc().gui.screen(); }
    public static boolean key(int k) { return InputConstants.isKeyDown(mc().getWindow(), k); }
    public static SimpleSoundInstance click() { return SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1f); }
    public static boolean hudHidden() { return mc().gui.hud.isHidden() || mc().getDebugOverlay().showDebugScreen(); }
    public static FogType fog(Camera c) { return c.getFluidInCamera(); }
    public static Camera camera() { return mc().gameRenderer.mainCamera(); }
    public static Screen options(Screen parent) { return new OptionsScreen(parent, mc().options, false); }
    /** Bild als Textur anmelden. weich = HD-Capes glätten, damit Kanten nicht flimmern. */
    public static void texture(Identifier id, NativeImage img, boolean weich) {
        mc().getTextureManager().register(id, new DynamicTexture(() -> "qeekers", img) {{ if (weich) sampler = RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR); }});
    }
}
