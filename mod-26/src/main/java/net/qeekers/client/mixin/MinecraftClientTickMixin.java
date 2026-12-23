package net.qeekers.client.mixin;

import net.qeekers.client.Mc;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.qeekers.client.emotes.EmoteManager;
import net.qeekers.client.styles.Styles;
import net.qeekers.client.ui.QeekersMenuScreen;
import net.qeekers.client.ui.QeekersTitleScreen;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
public class MinecraftClientTickMixin {
    @Unique private boolean qeekers$menuKey;

    @Inject(method = "tick", at = @At("HEAD"))
    private void qeekers$before(CallbackInfo ci) { Styles.before((Minecraft) (Object) this); }

    @Inject(method = "tick", at = @At("TAIL"))
    private void qeekers$tick(CallbackInfo ci) {
        Minecraft mc = (Minecraft) (Object) this;
        EmoteManager.tick(mc);
        Styles.tick(mc);
        // Rechte Shift-Taste öffnet das Qeekers-Menü (im Spiel oder im Startbildschirm)
        boolean down = Mc.key(InputConstants.KEY_RSHIFT);
        if (down && !qeekers$menuKey && (Mc.screen() == null && mc.player != null
                || Mc.screen() instanceof TitleScreen || Mc.screen() instanceof QeekersTitleScreen))
            Mc.screen(new QeekersMenuScreen(Mc.screen()));
        qeekers$menuKey = down;
    }
}
