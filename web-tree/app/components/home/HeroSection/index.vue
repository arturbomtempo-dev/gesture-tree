<script setup lang="ts">
import { ArrowDown, Play } from 'lucide-vue-next';
import { FILM_ANCHOR } from '~/data/navigation';

const WORDS = ['amor', 'família', 'esperança', 'gratidão', 'união'] as const;

const { revealed } = useIntro();
</script>

<template>
    <section
        id="home"
        class="hero"
        :class="{ 'is-visible': revealed }"
        aria-labelledby="hero-title"
    >
        <picture class="hero__media">
            <source
                media="(max-width: 47.99rem)"
                srcset="/images/hero-portrait-600.webp 600w, /images/hero-portrait-900.webp 900w"
                sizes="100vw"
            />
            <img
                class="hero__image"
                src="/images/hero-1440.webp"
                srcset="/images/hero-1440.webp 1440w, /images/hero-2400.webp 2400w"
                sizes="100vw"
                width="2400"
                height="1600"
                alt=""
                fetchpriority="high"
            />
        </picture>
        <div class="hero__shade" aria-hidden="true" />

        <div class="hero__content container">
            <p class="hero__eyebrow hero__step">
                <span class="hero__dot" aria-hidden="true" />
                Feliz Natal
            </p>
            <h1 id="hero-title" class="hero__title hero__step">
                <span class="hero__title-line">O Natal é tempo de</span>
                <RotatingWord :words="WORDS" :active="revealed" class="hero__word" />
            </h1>
            <p class="hero__lead hero__step">
                Uma época para desacelerar, voltar para casa e lembrar do que realmente importa: as
                pessoas que amamos e a luz que nasceu para todos nós.
            </p>
            <div class="hero__actions hero__step">
                <BaseButton href="#meaning">Descubra o significado</BaseButton>
                <BaseButton :href="`#${FILM_ANCHOR}`" variant="ghost">
                    <Play />
                    Assista ao vídeo
                </BaseButton>
            </div>
        </div>

        <a href="#together" class="hero__scroll hero__step" aria-label="Ir para a próxima seção">
            <span>Role</span>
            <ArrowDown class="hero__scroll-icon" />
        </a>
    </section>
</template>

<style scoped>
.hero {
    position: relative;
    display: grid;
    align-items: center;
    min-height: 100svh;
    padding-block: calc(var(--header-height) + 3rem) 7rem;
    overflow: hidden;
    isolation: isolate;
    text-align: center;
}

.hero__media {
    position: absolute;
    inset: 0;
    z-index: -2;
}

.hero__image {
    width: 100%;
    height: 100%;
    object-fit: cover;
    transform: scale(1.14);
    transition: transform 3.2s var(--ease-out-expo);
}

.is-visible .hero__image {
    transform: scale(1);
}

.hero__shade {
    position: absolute;
    inset: 0;
    z-index: -1;
    background:
        radial-gradient(ellipse 70% 55% at 50% 50%, rgb(2 3 10 / 0.55), transparent 75%),
        linear-gradient(
            180deg,
            rgb(2 3 10 / 0.6) 0%,
            rgb(2 3 10 / 0.25) 30%,
            rgb(2 3 10 / 0.45) 70%,
            var(--color-night) 100%
        );
}

.hero__content {
    display: grid;
    justify-items: center;
    gap: clamp(1.5rem, 3.5vh, 2.25rem);
}

.hero__step {
    opacity: 0;
    transform: translateY(1.25rem);
    transition:
        opacity 1.1s var(--ease-out-quart) var(--step-delay),
        transform 1.3s var(--ease-out-expo) var(--step-delay);
}

.is-visible .hero__step {
    opacity: 1;
    transform: none;
}

.hero__eyebrow {
    --step-delay: 0.35s;

    display: inline-flex;
    align-items: center;
    gap: 0.85rem;
    font-family: var(--font-mono);
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.32em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.hero__dot {
    width: 0.4rem;
    height: 0.4rem;
    border-radius: 50%;
    background: var(--color-gold);
    box-shadow:
        0 0 10px 2px rgb(236 200 130 / 0.7),
        0 0 36px 10px rgb(236 200 130 / 0.2);
    animation: breathe 3.6s ease-in-out infinite;
}

.hero__title {
    --step-delay: 0.5s;

    display: grid;
    font-family: var(--font-display);
    font-weight: 300;
    line-height: 1.02;
    letter-spacing: -0.025em;
    text-shadow: 0 0.1em 1.2em rgb(2 3 10 / 0.6);
}

.hero__title-line {
    font-size: clamp(2.35rem, 7vw, 5.5rem);
    text-wrap: balance;
}

.hero__word {
    font-size: clamp(3.4rem, 12vw, 9rem);
    font-style: italic;
    line-height: 1.1;
    color: var(--color-gold);
    text-shadow:
        0 0 0.4em rgb(236 200 130 / 0.35),
        0 0.1em 1.2em rgb(2 3 10 / 0.6);
}

.hero__lead {
    --step-delay: 0.75s;

    max-width: 34rem;
    font-size: clamp(1.02rem, 1.6vw, 1.18rem);
    line-height: 1.75;
    color: var(--color-text-soft);
    text-wrap: balance;
}

.hero__actions {
    --step-delay: 0.95s;

    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.85rem;
    margin-top: 0.5rem;
}

.hero__scroll {
    --step-delay: 1.4s;

    position: absolute;
    left: 50%;
    bottom: max(1.75rem, env(safe-area-inset-bottom));
    display: grid;
    justify-items: center;
    gap: 0.6rem;
    padding: 0.5rem;
    font-family: var(--font-mono);
    font-size: 0.64rem;
    letter-spacing: 0.3em;
    text-transform: uppercase;
    color: var(--color-muted);
    translate: -50% 0;
    transition-property: opacity, transform, color;
}

.hero__scroll:hover {
    color: var(--color-gold);
}

.hero__scroll-icon {
    width: 1rem;
    height: 1rem;
    animation: nudge 2.4s ease-in-out infinite;
}

@keyframes breathe {
    0%,
    100% {
        opacity: 1;
        transform: scale(1);
    }

    50% {
        opacity: 0.55;
        transform: scale(0.8);
    }
}

@keyframes nudge {
    0%,
    100% {
        transform: translateY(0);
    }

    50% {
        transform: translateY(0.35rem);
    }
}

@media (max-width: 29.99rem) {
    .hero__actions {
        flex-direction: column;
        width: 100%;
    }

    .hero__actions > * {
        width: 100%;
    }
}

@media (max-height: 40rem) and (max-width: 47.99rem) {
    .hero__scroll {
        display: none;
    }
}

@media (prefers-reduced-motion: reduce) {
    .hero__image,
    .hero__step {
        transform: none;
        transition: opacity 0.6s ease;
    }

    .hero__dot,
    .hero__scroll-icon {
        animation: none;
    }
}
</style>
