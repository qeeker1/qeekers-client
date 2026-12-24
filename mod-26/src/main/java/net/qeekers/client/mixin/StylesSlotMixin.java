package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.world.inventory.Slot;
import net.qeekers.client.styles.Sorter;
import net.qeekers.client.styles.StyleDefs;
import net.qeekers.client.styles.Styles;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Rüstung mit Explosionsschutz im Inventar farbig hinterlegen. */
@Mixin(AbstractContainerScreen.class)
public class StylesSlotMixin {
    @Inject(method = "extractSlot", at = @At("HEAD"))
    private void qeekers$blast(CallbackInfo ci, @Local(argsOnly = true) GuiGraphicsExtractor ctx, @Local(argsOnly = true) Slot slot) {
        if (slot.index == 0) Sorter.label(ctx, 0, 0);
        int c = StyleDefs.BLAST[StyleDefs.get("blast")];
        if (c != 0 && Styles.blast(slot.getItem())) ctx.fill(slot.x, slot.y, slot.x + 16, slot.y + 16, c & 0xFFFFFF | 0xA0000000);
    }
}
