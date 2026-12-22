package net.qeekers.client.mixin;

import net.minecraft.client.gl.GpuSampler;
import net.minecraft.client.texture.AbstractTexture;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.gen.Accessor;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(AbstractTexture.class)
public interface AbstractTextureAccessor {
    @Accessor("sampler") void qeekers$sampler(GpuSampler sampler);
}
