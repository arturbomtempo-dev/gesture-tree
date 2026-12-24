<script setup lang="ts">
import { Gift, Sparkles, Users, UtensilsCrossed } from 'lucide-vue-next';

const VALUES = [
    {
        icon: Users,
        title: 'Being with family',
        text: 'Home is less a place than the people in it. Christmas brings us back to them, and to the hugs we waited all year for.',
    },
    {
        icon: UtensilsCrossed,
        title: 'Sharing moments',
        text: 'A long dinner, old stories and new laughter. The memories we make around the table outlast every decoration.',
    },
    {
        icon: Gift,
        title: 'Exchanging gifts',
        text: 'A gift is a way of saying "I thought of you". What is given with love is worth far more than what it costs.',
    },
    {
        icon: Sparkles,
        title: 'Doing it together',
        text: 'Decorating the tree, cooking, singing slightly off key. Christmas is better when everyone has a part in it.',
    },
] as const;
</script>

<template>
    <section id="together" class="together section" aria-labelledby="together-title">
        <div class="together__inner container">
            <div class="together__media">
                <figure v-reveal class="together__photo together__photo--main">
                    <img
                        src="/images/table-720.webp"
                        srcset="/images/table-720.webp 720w, /images/table-1200.webp 1200w"
                        sizes="(min-width: 60rem) 30rem, 80vw"
                        width="1200"
                        height="1800"
                        alt="A Christmas dinner table lit by candles, set for a family gathering"
                        loading="lazy"
                        decoding="async"
                    />
                </figure>
                <figure v-reveal="200" class="together__photo together__photo--detail">
                    <img
                        src="/images/gift-600.webp"
                        srcset="/images/gift-600.webp 600w, /images/gift-1000.webp 1000w"
                        sizes="(min-width: 60rem) 18rem, 50vw"
                        width="1000"
                        height="667"
                        alt="Hands offering a wrapped Christmas gift in front of a decorated tree"
                        loading="lazy"
                        decoding="async"
                    />
                </figure>
            </div>

            <div class="together__body">
                <SectionHeading v-reveal eyebrow="What matters most" title-id="together-title">
                    <template #title>
                        The best gifts are not under the tree. <em>They are around it.</em>
                    </template>
                    Long before the first present is opened, the best part of Christmas has already
                    begun: being together, giving our time and making room for the people we love.
                </SectionHeading>

                <ul class="together__values">
                    <li
                        v-for="(value, index) in VALUES"
                        :key="value.title"
                        v-reveal="index * 90"
                        class="together__value"
                    >
                        <span class="together__icon" aria-hidden="true">
                            <component :is="value.icon" />
                        </span>
                        <h3 class="together__value-title">{{ value.title }}</h3>
                        <p class="together__value-text">{{ value.text }}</p>
                    </li>
                </ul>
            </div>
        </div>
    </section>
</template>

<style scoped>
.together__inner {
    display: grid;
    gap: clamp(3.5rem, 8vw, 6rem);
}

.together__media {
    position: relative;
    width: min(100%, 30rem);
    margin-inline: auto;
    padding-bottom: 3.5rem;
}

.together__photo {
    overflow: hidden;
    border-radius: var(--radius-large);
    background: var(--color-night-raised);
}

.together__photo img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.together__photo--main {
    aspect-ratio: 4 / 5;
    width: 82%;
    border: 1px solid var(--color-line);
    box-shadow: 0 3rem 6rem -2rem rgb(0 0 0 / 0.85);
}

.together__photo--detail {
    position: absolute;
    right: 0;
    bottom: 0;
    width: 52%;
    aspect-ratio: 1;
    border: 1px solid var(--color-gold-soft);
    box-shadow:
        0 2rem 4rem -1rem rgb(0 0 0 / 0.9),
        0 0 0 0.5rem var(--color-night);
}

.together__body {
    display: grid;
    gap: clamp(2.5rem, 5vw, 3.5rem);
}

.together__values {
    display: grid;
    gap: 1px;
    overflow: hidden;
    border: 1px solid var(--color-line);
    border-radius: var(--radius-large);
    background: var(--color-line);
}

.together__value {
    display: grid;
    align-content: start;
    gap: 0.75rem;
    padding: clamp(1.5rem, 3vw, 2rem);
    background: rgb(5 7 16 / 0.92);
}

.together__icon {
    display: grid;
    place-items: center;
    width: 2.75rem;
    height: 2.75rem;
    margin-bottom: 0.5rem;
    border: 1px solid var(--color-gold-soft);
    border-radius: 50%;
    background: var(--color-gold-faint);
    color: var(--color-gold);
}

.together__icon svg {
    width: 1.2rem;
    height: 1.2rem;
    stroke-width: 1.5;
}

.together__value-title {
    font-family: var(--font-display);
    font-size: 1.4rem;
    font-weight: 400;
    line-height: 1.2;
}

.together__value-text {
    font-size: 0.95rem;
    line-height: 1.7;
    color: var(--color-muted);
}

@media (min-width: 40rem) {
    .together__values {
        grid-template-columns: repeat(2, 1fr);
    }
}

@media (min-width: 60rem) {
    .together__inner {
        grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);
        align-items: center;
    }

    .together__media {
        position: sticky;
        top: calc(var(--header-height) + 2rem);
        align-self: start;
    }
}
</style>
