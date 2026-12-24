package net.qeekers.client.mixin;

import com.llamalad7.mixinextras.sugar.Local;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.inventory.SlotWidget;
import net.qeekers.client.styles.Sorter;
import net.qeekers.client.styles.StyleDefs;
import net.qeekers.client.styles.Styles;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Ab 26.4 ist jeder Inventarplatz ein eigenes Bauteil. */
@Mixin(SlotWidget.class)
public class StylesSlotMixin {
    @Inject(method = "extractWidgetRenderState", at = @At("HEAD"))
    private void qeekers$blast(CallbackInfo ci, @Local(argsOnly = true) GuiGraphicsExtractor ctx) {
        SlotWidget w = (SlotWidget) (Object) this;
        if (w.slot().index == 0) Sorter.label(ctx, w.getX() - w.slot().x, w.getY() - w.slot().y);
        int c = StyleDefs.BLAST[StyleDefs.get("blast")];
        if (c != 0 && Styles.blast(w.slot().getItem())) ctx.fill(w.getX(), w.getY(), w.getX() + w.getWidth(), w.getY() + w.getHeight(), c & 0xFFFFFF | 0xA0000000);
    }
}
