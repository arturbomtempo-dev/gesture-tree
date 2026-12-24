<script setup lang="ts">
import { ArrowUpRight, RotateCcw } from 'lucide-vue-next';
import { NAVIGATION } from '~/data/navigation';
import { AUTHOR, PHOTO_CREDITS } from '~/data/site';

const { replay } = useIntro();
const { name } = useRecipient();

const tagline = computed(() =>
    name.value
        ? `${name.value}, que a luz do Natal fique com você e sua família o ano inteiro.`
        : 'Que a luz do Natal fique com você e sua família o ano inteiro.'
);
const year = new Date().getFullYear();

function separatorAfter(index: number): string {
    const remaining = PHOTO_CREDITS.length - 1 - index;

    if (remaining === 0) {
        return '';
    }

    return remaining === 1 ? ' e ' : ', ';
}
</script>

<template>
    <footer class="site-footer">
        <div class="site-footer__glow" aria-hidden="true" />
        <div class="site-footer__inner container">
            <div class="site-footer__top">
                <div class="site-footer__brand">
                    <a href="#home" class="site-footer__logo">
                        <StarMark class="site-footer__mark" />
                        <span>Feliz Natal</span>
                    </a>
                    <p class="site-footer__tagline">{{ tagline }}</p>
                </div>

                <nav aria-label="Rodapé">
                    <ul class="site-footer__links">
                        <li v-for="item in NAVIGATION" :key="item.id">
                            <a :href="`#${item.id}`" class="site-footer__link">{{ item.label }}</a>
                        </li>
                    </ul>
                </nav>
            </div>

            <div class="site-footer__signature">
                <p class="site-footer__made">Escrito e desenvolvido por</p>
                <a :href="AUTHOR.url" class="site-footer__author" target="_blank" rel="noopener">
                    {{ AUTHOR.name }}
                    <ArrowUpRight class="site-footer__arrow" />
                </a>
            </div>

            <div class="site-footer__bottom">
                <p class="site-footer__credits">
                    &copy; {{ year }}. Fotos de
                    <template v-for="(credit, index) in PHOTO_CREDITS" :key="credit.name"
                        ><a :href="credit.url" target="_blank" rel="noopener">{{ credit.name }}</a
                        >{{ separatorAfter(index) }}</template
                    >
                    no Unsplash.
                </p>
                <button type="button" class="site-footer__replay" @click="replay">
                    <RotateCcw />
                    Rever a estrela
                </button>
            </div>
        </div>
    </footer>
</template>

<style scoped>
.site-footer {
    position: relative;
    overflow: hidden;
    padding-block: clamp(4rem, 9vw, 6rem) max(2rem, env(safe-area-inset-bottom));
    border-top: 1px solid var(--color-line);
    background: linear-gradient(180deg, rgb(8 11 24 / 0.6), var(--color-night));
}

.site-footer__glow {
    position: absolute;
    left: 50%;
    top: -12rem;
    width: min(60rem, 140vw);
    aspect-ratio: 2;
    border-radius: 50%;
    background: radial-gradient(closest-side, rgb(236 200 130 / 0.12), transparent);
    transform: translateX(-50%);
    pointer-events: none;
}

.site-footer__inner {
    position: relative;
    display: grid;
    gap: clamp(3rem, 7vw, 4.5rem);
}

.site-footer__top {
    display: grid;
    gap: 2.5rem;
}

.site-footer__brand {
    display: grid;
    gap: 1rem;
    max-width: 24rem;
}

.site-footer__logo {
    display: inline-flex;
    align-items: center;
    gap: 0.7rem;
    font-family: var(--font-display);
    font-size: 1.4rem;
}

.site-footer__mark {
    font-size: 1.5rem;
}

.site-footer__tagline {
    color: var(--color-muted);
    line-height: 1.7;
}

.site-footer__links {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem 1.75rem;
}

.site-footer__link {
    display: inline-block;
    padding-block: 0.4rem;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--color-muted);
    transition: color 0.3s ease;
}

.site-footer__link:hover {
    color: var(--color-gold);
}

.site-footer__signature {
    display: grid;
    gap: 0.75rem;
    padding-block: clamp(2rem, 5vw, 3rem);
    border-block: 1px solid var(--color-line);
}

.site-footer__made {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    letter-spacing: 0.28em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.site-footer__author {
    display: inline-flex;
    align-items: center;
    gap: 0.4em;
    width: fit-content;
    font-family: var(--font-display);
    font-size: clamp(2.5rem, 9vw, 6rem);
    font-weight: 300;
    line-height: 1;
    letter-spacing: -0.03em;
    transition: color 0.4s ease;
}

.site-footer__arrow {
    width: 0.55em;
    height: 0.55em;
    color: var(--color-gold);
    stroke-width: 1.25;
    transition: transform 0.5s var(--ease-out-expo);
}

.site-footer__author:hover {
    color: var(--color-gold-bright);
}

.site-footer__author:hover .site-footer__arrow {
    transform: translate(0.08em, -0.08em);
}

.site-footer__bottom {
    display: grid;
    gap: 1.25rem;
    font-size: 0.85rem;
    color: var(--color-muted);
}

.site-footer__credits a {
    color: var(--color-text-soft);
    text-decoration: underline;
    text-decoration-color: var(--color-line);
    text-underline-offset: 0.2em;
    transition: text-decoration-color 0.3s ease;
}

.site-footer__credits a:hover {
    text-decoration-color: var(--color-gold);
}

.site-footer__replay {
    display: inline-flex;
    align-items: center;
    gap: 0.6rem;
    width: fit-content;
    min-height: 2.75rem;
    padding: 0;
    border: 0;
    background: none;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--color-gold);
    cursor: pointer;
}

.site-footer__replay svg {
    width: 1rem;
    height: 1rem;
    transition: transform 0.6s var(--ease-out-expo);
}

.site-footer__replay:hover svg {
    transform: rotate(-180deg);
}

@media (min-width: 48rem) {
    .site-footer__top {
        grid-template-columns: 1fr auto;
        align-items: end;
    }

    .site-footer__bottom {
        grid-template-columns: 1fr auto;
        align-items: center;
    }
}
</style>
