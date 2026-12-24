<script setup lang="ts">
const { revealed } = useIntro();
</script>

<template>
    <section class="greeting" :class="{ 'is-visible': revealed }">
        <span class="greeting__star" aria-hidden="true" />
        <h1 class="greeting__title">
            <RevealText text="Merry Christmas" :active="revealed" :delay="350" />
        </h1>
    </section>
</template>

<style scoped>
.greeting {
    display: grid;
    place-items: center;
    align-content: center;
    gap: clamp(2rem, 5vh, 3.5rem);
    min-height: 100dvh;
    padding: 2rem 1.5rem;
    text-align: center;
}

.greeting__star {
    width: 0.45rem;
    height: 0.45rem;
    border-radius: 50%;
    background: var(--color-gold);
    box-shadow:
        0 0 12px 3px rgb(236 200 130 / 0.7),
        0 0 56px 18px rgb(236 200 130 / 0.22);
    opacity: 0;
    transform: scale(5);
}

.is-visible .greeting__star {
    animation:
        star-settle 1.8s var(--ease-out-expo) forwards,
        star-breathe 3.6s ease-in-out 1.8s infinite;
}

.greeting__title {
    margin: 0;
    font-family: var(--font-display);
    font-size: clamp(3.25rem, 12vw, 9.5rem);
    font-weight: 300;
    line-height: 1;
    letter-spacing: -0.025em;
    color: var(--color-text);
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
    .greeting__star,
    .is-visible .greeting__star {
        opacity: 1;
        transform: none;
        animation: none;
    }
}
</style>
