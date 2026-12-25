<script setup lang="ts">
const { greeting } = useRecipient();
const section = useTemplateRef<HTMLElement>('section');
const seen = ref(false);
const visible = useElementVisibility(section, { threshold: 0.2 });

watch(visible, (isVisible) => {
    if (isVisible) {
        seen.value = true;
    }
});
</script>

<template>
    <section
        id="share"
        ref="section"
        class="share section"
        :class="{ 'is-seen': seen }"
        aria-labelledby="share-title"
    >
        <picture class="share__media">
            <source
                media="(max-width: 47.99rem)"
                srcset="
                    /images/couple-portrait-600.webp 600w,
                    /images/couple-portrait-900.webp 900w
                "
                sizes="100vw"
            />
            <img
                class="share__image"
                src="/images/couple-1440.webp"
                srcset="/images/couple-1440.webp 1440w, /images/couple-2400.webp 2400w"
                sizes="100vw"
                width="2400"
                height="1600"
                alt=""
                loading="lazy"
                decoding="async"
            />
        </picture>
        <div class="share__shade" aria-hidden="true" />

        <div class="share__content container">
            <div class="share__intro">
                <span class="share__star" aria-hidden="true" />
                <p class="share__eyebrow">Passe a luz adiante</p>
                <h2 id="share-title" class="share__title">
                    <RevealText :text="greeting" :active="seen" :delay="250" />
                </h2>
                <p v-reveal="300" class="share__text">
                    Gostou? Envie este cartão para quem você ama. Basta escrever o nome, copiar a
                    mensagem e colar onde quiser: o link já vai personalizado para a pessoa.
                </p>
            </div>
            <GreetingCardBuilder v-reveal="450" class="share__builder" />
        </div>
    </section>
</template>

<style scoped>
.share {
    display: grid;
    align-items: center;
    min-height: min(100svh, 50rem);
    overflow: hidden;
    isolation: isolate;
    text-align: center;
}

.share__media {
    position: absolute;
    inset: 0;
    z-index: -2;
}

.share__image {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.share__shade {
    position: absolute;
    inset: 0;
    z-index: -1;
    background:
        radial-gradient(ellipse 65% 50% at 50% 50%, rgb(2 3 10 / 0.6), transparent 80%),
        linear-gradient(
            180deg,
            var(--color-night) 0%,
            rgb(2 3 10 / 0.35) 30%,
            rgb(2 3 10 / 0.4) 70%,
            var(--color-night) 100%
        );
}

.share__content {
    display: grid;
    justify-items: center;
    gap: clamp(2rem, 5vw, 2.5rem);
}

.share__intro {
    display: grid;
    justify-items: center;
    gap: clamp(1rem, 2.5vh, 1.5rem);
}

.share__star {
    width: 0.45rem;
    height: 0.45rem;
    margin-bottom: 0.5rem;
    border-radius: 50%;
    background: var(--color-gold);
    box-shadow:
        0 0 12px 3px rgb(236 200 130 / 0.7),
        0 0 56px 18px rgb(236 200 130 / 0.22);
    opacity: 0;
    transform: scale(5);
}

.is-seen .share__star {
    animation:
        star-settle 1.8s var(--ease-out-expo) forwards,
        star-breathe 3.6s ease-in-out 1.8s infinite;
}

.share__eyebrow {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.32em;
    text-transform: uppercase;
    color: var(--color-gold);
    opacity: 0;
    transition: opacity 1s ease 0.2s;
}

.is-seen .share__eyebrow {
    opacity: 1;
}

.share__title {
    font-family: var(--font-display);
    font-size: clamp(2.75rem, 11vw, 6.5rem);
    text-wrap: balance;
    font-weight: 300;
    line-height: 1;
    letter-spacing: -0.025em;
}

.share__text {
    max-width: 30rem;
    font-size: clamp(1rem, 1.5vw, 1.1rem);
    line-height: 1.75;
    color: var(--color-text-soft);
    text-wrap: balance;
}

.share__builder {
    justify-self: center;
}

@media (min-width: 60rem) {
    .share {
        text-align: left;
    }

    .share__shade {
        background:
            linear-gradient(
                90deg,
                rgb(2 3 10 / 0.75) 0%,
                rgb(2 3 10 / 0.35) 55%,
                rgb(2 3 10 / 0.55) 100%
            ),
            linear-gradient(
                180deg,
                var(--color-night) 0%,
                transparent 25%,
                transparent 75%,
                var(--color-night) 100%
            );
    }

    .share__content {
        grid-template-columns: minmax(0, 1fr) minmax(0, 30rem);
        align-items: center;
        gap: clamp(3rem, 6vw, 6rem);
    }

    .share__intro {
        justify-items: start;
    }

    .share__builder {
        justify-self: end;
    }
}

@keyframes star-settle {
    from {
        opacity: 0;
        transform: scale(5);
    }

    to {
        opacity: 1;
        transform: scale(1);
    }
}

@keyframes star-breathe {
    0%,
    100% {
        opacity: 1;
        transform: scale(1);
    }

    50% {
        opacity: 0.6;
        transform: scale(0.8);
    }
}

@media (prefers-reduced-motion: reduce) {
    .share__star,
    .is-seen .share__star {
        opacity: 1;
        transform: none;
        animation: none;
    }

    .share__eyebrow {
        opacity: 1;
    }
}
</style>
