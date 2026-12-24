package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.gui.DrawContext;
import net.minecraft.client.gui.screen.ingame.HandledScreen;
import net.minecraft.screen.slot.Slot;
import net.qeekers.client.styles.Sorter;
import net.qeekers.client.styles.StyleDefs;
import net.qeekers.client.styles.Styles;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Rüstung mit Explosionsschutz im Inventar farbig hinterlegen. */
@Mixin(HandledScreen.class)
public class StylesSlotMixin {
    @Inject(method = "drawSlot", at = @At("HEAD"))
    private void qeekers$blast(CallbackInfo ci, @Local(argsOnly = true) DrawContext ctx, @Local(argsOnly = true) Slot slot) {
        if (slot.id == 0) Sorter.label(ctx, 0, 0);
        int c = StyleDefs.BLAST[StyleDefs.get("blast")];
        if (c != 0 && Styles.blast(slot.getStack())) ctx.fill(slot.x, slot.y, slot.x + 16, slot.y + 16, c & 0xFFFFFF | 0xA0000000);
    }
}
