<script setup lang="ts">
import { ChristmasTreeIntro, type RevealFrame } from '~/engine/intro';

const SKIP_DELAY = 1600;
const IDLE_TIMEOUT = 600;

const { revealed, beginReveal, finish } = useIntro();
const root = useTemplateRef<HTMLElement>('root');
const canvas = useTemplateRef<HTMLCanvasElement>('canvas');
const bloom = useTemplateRef<HTMLCanvasElement>('bloom');
const skipReady = ref(false);

let intro: ChristmasTreeIntro | null = null;
let skipTimer: ReturnType<typeof setTimeout> | undefined;

function applyReveal({ x, y, radius, feather }: RevealFrame): void {
    const style = root.value?.style;

    if (!style) {
        return;
    }

    style.setProperty('--reveal-x', `${x}px`);
    style.setProperty('--reveal-y', `${y}px`);
    style.setProperty('--reveal-radius', `${radius}px`);
    style.setProperty('--reveal-feather', `${feather}px`);
}

function resize(width: number, height: number): void {
    intro?.resize(width, height, getPixelRatio());
}

function skip(): void {
    intro?.skip();
}

onKeyStroke('Escape', skip);

useResizeObserver(root, ([entry]) => {
    if (entry) {
        resize(entry.contentRect.width, entry.contentRect.height);
    }
});

onMounted(async () => {
    window.scrollTo({ top: 0, behavior: 'instant' });

    if (prefersReducedMotion()) {
        finish();
        return;
    }

    const fontFamily = readCssVariable('--font-mono', 'monospace');

    await loadFont(fontFamily);
    await waitForIdle(IDLE_TIMEOUT);

    if (!root.value || !canvas.value || !bloom.value) {
        return;
    }

    intro = new ChristmasTreeIntro(canvas.value, bloom.value, {
        fontFamily,
        onRevealStart: beginReveal,
        onReveal: applyReveal,
        onComplete: finish,
    });

    resize(root.value.clientWidth, root.value.clientHeight);
    intro.start();
    skipTimer = setTimeout(() => (skipReady.value = true), SKIP_DELAY);
});

onBeforeUnmount(() => {
    clearTimeout(skipTimer);
    intro?.destroy();
    intro = null;
});
</script>

<template>
    <div ref="root" class="tree-intro" :class="{ 'is-revealing': revealed }">
        <div class="tree-intro__stage">
            <canvas
                ref="canvas"
                class="tree-intro__canvas"
                role="img"
                aria-label="Uma árvore de Natal feita de caracteres cresce, acende a estrela e se abre em uma explosão de luz"
            />
            <canvas ref="bloom" class="tree-intro__bloom" aria-hidden="true" />
            <div class="tree-intro__vignette" aria-hidden="true" />
            <button
                type="button"
                class="tree-intro__skip"
                :class="{ 'is-ready': skipReady && !revealed }"
                :tabindex="skipReady && !revealed ? 0 : -1"
                @click="skip"
            >
                Pular intro
            </button>
        </div>
        <div class="tree-intro__flash" aria-hidden="true" />
    </div>
</template>

<style scoped>
.tree-intro {
    --reveal-x: 50%;
    --reveal-y: 30%;
    --reveal-radius: 0px;
    --reveal-feather: 0px;

    position: fixed;
    inset: 0;
    z-index: 100;
    overflow: hidden;
}

.tree-intro.is-revealing {
    pointer-events: none;
}

.tree-intro__stage {
    position: absolute;
    inset: 0;
    background: var(--color-night);
}

.is-revealing .tree-intro__stage {
    -webkit-mask-image: radial-gradient(
        circle at var(--reveal-x) var(--reveal-y),
        transparent var(--reveal-radius),
        #000 calc(var(--reveal-radius) + var(--reveal-feather))
    );
    mask-image: radial-gradient(
        circle at var(--reveal-x) var(--reveal-y),
        transparent var(--reveal-radius),
        #000 calc(var(--reveal-radius) + var(--reveal-feather))
    );
}

.tree-intro__canvas,
.tree-intro__bloom {
    position: absolute;
    inset: 0;
    display: block;
    width: 100%;
    height: 100%;
}

.tree-intro__bloom {
    mix-blend-mode: screen;
    opacity: 0.55;
    pointer-events: none;
}

.tree-intro__vignette {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background: radial-gradient(ellipse at center, transparent 50%, rgb(0 0 0 / 0.5) 100%);
}

.tree-intro__flash {
    position: absolute;
    inset: 0;
    pointer-events: none;
    opacity: 0;
    background: radial-gradient(
        circle at var(--reveal-x) var(--reveal-y),
        rgb(255 240 214 / 0.55),
        rgb(236 200 130 / 0.18) 22vmax,
        transparent 60vmax
    );
}

.is-revealing .tree-intro__flash {
    animation: burst-flash 1.4s cubic-bezier(0.2, 0.7, 0.3, 1) forwards;
}

@keyframes burst-flash {
    0% {
        opacity: 0;
    }

    12% {
        opacity: 1;
    }

    100% {
        opacity: 0;
    }
}

.tree-intro__skip {
    position: absolute;
    right: max(1.5rem, env(safe-area-inset-right));
    bottom: max(1.5rem, env(safe-area-inset-bottom));
    padding: 0.75rem 1rem;
    border: 0;
    background: none;
    color: var(--color-muted);
    font-family: var(--font-mono);
    font-size: 0.7rem;
    letter-spacing: 0.24em;
    text-transform: uppercase;
    cursor: pointer;
    opacity: 0;
    pointer-events: none;
    transition:
        opacity 0.8s ease,
        color 0.3s ease;
}

.tree-intro__skip.is-ready {
    opacity: 0.7;
    pointer-events: auto;
}

.tree-intro__skip.is-ready:hover {
    opacity: 1;
    color: var(--color-gold);
}
</style>
