package net.qeekers.client.mixin;

import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.VanillaPackResourcesBuilder;
import net.qeekers.client.QeekersClient;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Ohne Fabric API lädt Minecraft keine Dateien aus Mods. Hier hängen wir Texturen und Sounds der Mod selbst ein. */
@Mixin(VanillaPackResourcesBuilder.class)
public abstract class DefaultResourcePackBuilderMixin {
    @Inject(method = "build", at = @At("HEAD"))
    private void qeekers$assets(CallbackInfoReturnable<?> cir) {
        VanillaPackResourcesBuilder self = (VanillaPackResourcesBuilder) (Object) this;
        FabricLoader.getInstance().getModContainer(QeekersClient.MOD_ID).flatMap(m -> m.findPath("assets")).ifPresent(p -> {
            self.exposeNamespace(QeekersClient.MOD_ID);
            self.pushAssetPath(PackType.CLIENT_RESOURCES, p);
        });
    }
}
