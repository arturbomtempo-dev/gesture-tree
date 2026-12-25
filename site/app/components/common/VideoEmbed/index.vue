<script setup lang="ts">
import { Play } from 'lucide-vue-next';

interface Props {
    title: string;
    videoId?: string | null;
}

const props = withDefaults(defineProps<Props>(), {
    videoId: null,
});

const playing = ref(false);
const thumbnailQuality = ref<'maxresdefault' | 'hqdefault'>('maxresdefault');

const thumbnail = computed(() =>
    props.videoId ? `https://i.ytimg.com/vi/${props.videoId}/${thumbnailQuality.value}.jpg` : ''
);

function handleThumbnailError(): void {
    thumbnailQuality.value = 'hqdefault';
}

const embedUrl = computed(() =>
    props.videoId
        ? `https://www.youtube-nocookie.com/embed/${props.videoId}?autoplay=1&rel=0&playsinline=1`
        : ''
);
</script>

<template>
    <div class="video-embed">
        <iframe
            v-if="videoId && playing"
            class="video-embed__frame"
            :src="embedUrl"
            :title="title"
            allow="
                accelerometer;
                autoplay;
                clipboard-write;
                encrypted-media;
                gyroscope;
                picture-in-picture;
                web-share;
            "
            referrerpolicy="strict-origin-when-cross-origin"
            allowfullscreen
        />
        <button
            v-else-if="videoId"
            type="button"
            class="video-embed__poster"
            :aria-label="`Reproduzir ${title}`"
            @click="playing = true"
        >
            <img
                class="video-embed__thumbnail"
                :src="thumbnail"
                alt=""
                loading="lazy"
                decoding="async"
                @error="handleThumbnailError"
            />
            <span class="video-embed__play">
                <Play />
            </span>
        </button>
        <div v-else class="video-embed__placeholder">
            <span class="video-embed__corners" aria-hidden="true" />
            <span class="video-embed__play is-idle" aria-hidden="true">
                <Play />
            </span>
            <p class="video-embed__status">Em breve</p>
            <p class="video-embed__title">{{ title }}</p>
        </div>
    </div>
</template>

<style scoped>
.video-embed {
    position: relative;
    width: 100%;
    aspect-ratio: 16 / 9;
    overflow: hidden;
    border: 1px solid var(--color-line);
    border-radius: var(--radius-large);
    background: var(--color-night-raised);
    box-shadow: 0 2.5rem 5rem -2rem rgb(0 0 0 / 0.8);
}

.video-embed__frame,
.video-embed__poster,
.video-embed__placeholder {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    border: 0;
}

.video-embed__poster {
    display: grid;
    place-items: center;
    padding: 0;
    background: none;
    cursor: pointer;
}

.video-embed__thumbnail {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    filter: brightness(0.82);
    transition:
        transform 0.8s var(--ease-out-expo),
        filter 0.5s ease;
}

.video-embed__poster:hover .video-embed__thumbnail {
    filter: brightness(1);
}

.video-embed__poster:hover .video-embed__thumbnail {
    transform: scale(1.03);
}

.video-embed__placeholder {
    display: grid;
    place-content: center;
    justify-items: center;
    gap: 0.9rem;
    padding: 1.5rem;
    text-align: center;
    background:
        radial-gradient(circle at 50% 42%, rgb(236 200 130 / 0.16), transparent 55%),
        radial-gradient(circle at 50% 120%, rgb(120 140 220 / 0.12), transparent 60%),
        var(--color-night-raised);
}

.video-embed__corners {
    position: absolute;
    inset: 1rem;
    pointer-events: none;
    background:
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) top left / 1.25rem 1px,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) top left / 1px 1.25rem,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) top right / 1.25rem 1px,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) top right / 1px 1.25rem,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) bottom left / 1.25rem 1px,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) bottom left / 1px 1.25rem,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) bottom right / 1.25rem 1px,
        linear-gradient(var(--color-gold-soft), var(--color-gold-soft)) bottom right / 1px 1.25rem;
    background-repeat: no-repeat;
}

.video-embed__play {
    position: relative;
    display: grid;
    place-items: center;
    width: clamp(3.5rem, 9vw, 4.75rem);
    aspect-ratio: 1;
    border-radius: 50%;
    background: var(--color-gold);
    color: var(--color-night);
    box-shadow: 0 0 3rem -0.5rem rgb(236 200 130 / 0.7);
    transition: transform 0.5s var(--ease-out-expo);
}

.video-embed__play svg {
    width: 38%;
    height: 38%;
    margin-left: 8%;
    fill: currentColor;
}

.video-embed__poster:hover .video-embed__play {
    transform: scale(1.08);
}

.video-embed__play.is-idle {
    background: transparent;
    border: 1px solid var(--color-gold-soft);
    color: var(--color-gold);
    box-shadow: none;
}

.video-embed__play.is-idle::after {
    content: '';
    position: absolute;
    inset: -1px;
    border: 1px solid var(--color-gold);
    border-radius: inherit;
    animation: pulse 2.8s var(--ease-out-quart) infinite;
}

.video-embed__status {
    margin-top: 0.4rem;
    font-family: var(--font-mono);
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.28em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.video-embed__title {
    font-family: var(--font-display);
    font-size: clamp(1.1rem, 2.2vw, 1.4rem);
    font-weight: 300;
    color: var(--color-text-soft);
}

@keyframes pulse {
    0% {
        opacity: 0.8;
        transform: scale(1);
    }

    100% {
        opacity: 0;
        transform: scale(1.6);
    }
}

@media (prefers-reduced-motion: reduce) {
    .video-embed__play.is-idle::after {
        animation: none;
        opacity: 0;
    }
}
</style>
