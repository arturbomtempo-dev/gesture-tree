<script setup lang="ts">
import { NightSkyScene } from '~/engine/night-sky';

const { revealed } = useIntro();
const canvas = useTemplateRef<HTMLCanvasElement>('canvas');

let scene: NightSkyScene | null = null;

function resize(width: number, height: number): void {
    scene?.resize(width, height, getPixelRatio());
}

function sync(active: boolean): void {
    if (!scene) {
        return;
    }

    if (active && !prefersReducedMotion()) {
        scene.start();
    } else {
        scene.stop();
        scene.renderStill();
    }
}

useResizeObserver(canvas, ([entry]) => {
    if (entry) {
        resize(entry.contentRect.width, entry.contentRect.height);
    }
});

onMounted(() => {
    if (!canvas.value) {
        return;
    }

    scene = new NightSkyScene(canvas.value);
    resize(canvas.value.clientWidth, canvas.value.clientHeight);
    watch(revealed, sync, { immediate: true });
});

onBeforeUnmount(() => {
    scene?.stop();
    scene = null;
});
</script>

<template>
    <canvas ref="canvas" class="night-sky" aria-hidden="true" />
</template>

<style scoped>
.night-sky {
    display: block;
    width: 100%;
    height: 100%;
    background: var(--color-night);
}
</style>
