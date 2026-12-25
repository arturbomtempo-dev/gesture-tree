<script setup lang="ts">
interface Props {
    eyebrow: string;
    titleId: string;
    align?: 'start' | 'center';
}

withDefaults(defineProps<Props>(), {
    align: 'start',
});
</script>

<template>
    <header class="section-heading" :class="`section-heading--${align}`">
        <p class="section-heading__eyebrow">{{ eyebrow }}</p>
        <h2 :id="titleId" class="section-heading__title">
            <slot name="title" />
        </h2>
        <div v-if="$slots.default" class="section-heading__lead">
            <slot />
        </div>
    </header>
</template>

<style scoped>
.section-heading {
    display: grid;
    gap: 1.4rem;
}

.section-heading--center {
    justify-items: center;
    text-align: center;
}

.section-heading__eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.9rem;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.28em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.section-heading__eyebrow::before {
    content: '';
    width: 2rem;
    height: 1px;
    background: linear-gradient(90deg, transparent, var(--color-gold));
}

.section-heading--center .section-heading__eyebrow::after {
    content: '';
    width: 2rem;
    height: 1px;
    background: linear-gradient(90deg, var(--color-gold), transparent);
}

.section-heading__title {
    max-width: 18ch;
    font-family: var(--font-display);
    font-size: clamp(2.25rem, 5.2vw, 4rem);
    font-weight: 300;
    line-height: 1.08;
    letter-spacing: -0.02em;
    text-wrap: balance;
}

.section-heading__title :slotted(em) {
    font-style: italic;
    color: var(--color-gold);
}

.section-heading__lead {
    max-width: 36rem;
    font-size: clamp(1.02rem, 1.5vw, 1.15rem);
    line-height: 1.75;
    color: var(--color-text-soft);
    text-wrap: pretty;
}
</style>
