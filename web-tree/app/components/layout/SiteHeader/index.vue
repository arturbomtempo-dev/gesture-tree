<script setup lang="ts">
import { Menu, Play, X } from 'lucide-vue-next';
import { FILM_ANCHOR, NAVIGATION } from '~/data/navigation';

const SCROLL_THRESHOLD = 24;

const { revealed } = useIntro();
const { y } = useWindowScroll();
const isDesktop = useMediaQuery('(min-width: 60rem)');
const active = useActiveSection(NAVIGATION.map((item) => item.id));
const menuOpen = ref(false);
const scrolled = computed(() => y.value > SCROLL_THRESHOLD);

function closeMenu(): void {
    menuOpen.value = false;
}

function toggleMenu(): void {
    menuOpen.value = !menuOpen.value;
}

onKeyStroke('Escape', closeMenu);

watch(isDesktop, (desktop) => desktop && closeMenu());

useHead({
    bodyAttrs: {
        class: computed(() => (menuOpen.value ? 'is-locked' : '')),
    },
});
</script>

<template>
    <header
        class="site-header"
        :class="{
            'is-visible': revealed,
            'is-scrolled': scrolled,
            'is-open': menuOpen,
        }"
    >
        <div class="site-header__bar container">
            <a href="#home" class="site-header__brand" @click="closeMenu">
                <StarMark class="site-header__mark" />
                <span>Feliz Natal</span>
            </a>

            <nav class="site-header__nav" aria-label="Principal">
                <ul class="site-header__links">
                    <li v-for="item in NAVIGATION" :key="item.id">
                        <a
                            :href="`#${item.id}`"
                            class="site-header__link"
                            :class="{ 'is-active': active === item.id }"
                            :aria-current="active === item.id ? 'location' : undefined"
                        >
                            {{ item.label }}
                        </a>
                    </li>
                </ul>
            </nav>

            <BaseButton
                :href="`#${FILM_ANCHOR}`"
                variant="ghost"
                size="small"
                class="site-header__cta"
            >
                <Play />
                Assista ao vídeo
            </BaseButton>

            <button
                type="button"
                class="site-header__toggle"
                aria-controls="mobile-menu"
                :aria-expanded="menuOpen"
                :aria-label="menuOpen ? 'Fechar menu' : 'Abrir menu'"
                @click="toggleMenu"
            >
                <X v-if="menuOpen" />
                <Menu v-else />
            </button>
        </div>

        <Transition name="menu">
            <div v-if="menuOpen" id="mobile-menu" class="site-header__menu">
                <nav class="site-header__menu-nav container" aria-label="Menu de navegação">
                    <ol class="site-header__menu-links">
                        <li
                            v-for="(item, index) in NAVIGATION"
                            :key="item.id"
                            class="site-header__menu-item"
                            :style="{ '--item-delay': `${120 + index * 70}ms` }"
                        >
                            <a
                                :href="`#${item.id}`"
                                class="site-header__menu-link"
                                :class="{ 'is-active': active === item.id }"
                                @click="closeMenu"
                            >
                                <span class="site-header__menu-index">
                                    {{ String(index + 1).padStart(2, '0') }}
                                </span>
                                {{ item.label }}
                            </a>
                        </li>
                    </ol>
                    <BaseButton
                        :href="`#${FILM_ANCHOR}`"
                        class="site-header__menu-cta"
                        @click="closeMenu"
                    >
                        <Play />
                        Assista ao vídeo
                    </BaseButton>
                </nav>
            </div>
        </Transition>
    </header>
</template>

<style scoped>
.site-header {
    position: fixed;
    inset: 0 0 auto;
    z-index: 50;
    padding-top: env(safe-area-inset-top);
    opacity: 0;
    visibility: hidden;
    transition:
        opacity 0.8s ease 0.6s,
        visibility 0s linear 1.4s;
}

.site-header.is-visible {
    opacity: 1;
    visibility: visible;
    transition:
        opacity 0.8s ease 0.6s,
        visibility 0s;
}

.site-header::before {
    content: '';
    position: absolute;
    inset: 0;
    border-bottom: 1px solid transparent;
    background: rgb(2 3 10 / 0);
    transition:
        background-color 0.4s ease,
        border-color 0.4s ease;
}

.site-header.is-scrolled::before,
.site-header.is-open::before {
    border-bottom-color: var(--color-line);
    background: rgb(2 3 10 / 0.72);
    -webkit-backdrop-filter: blur(16px) saturate(140%);
    backdrop-filter: blur(16px) saturate(140%);
}

.site-header__bar {
    position: relative;
    display: flex;
    align-items: center;
    gap: 2rem;
    height: var(--header-height);
    transform: translateY(-0.75rem);
    transition: transform 1s var(--ease-out-expo) 0.6s;
}

.is-visible .site-header__bar {
    transform: none;
}

.site-header__brand {
    display: inline-flex;
    align-items: center;
    gap: 0.7rem;
    margin-right: auto;
    font-family: var(--font-display);
    font-size: 1.2rem;
    font-weight: 400;
    letter-spacing: -0.01em;
    white-space: nowrap;
}

.site-header__mark {
    flex-shrink: 0;
    font-size: 1.35rem;
}

.site-header__nav {
    display: none;
}

.site-header__links {
    display: flex;
    gap: 0.35rem;
}

.site-header__link {
    position: relative;
    display: block;
    padding: 0.6rem 0.95rem;
    font-family: var(--font-mono);
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--color-muted);
    transition: color 0.3s ease;
}

.site-header__link::after {
    content: '';
    position: absolute;
    left: 50%;
    bottom: 0.15rem;
    width: 0.25rem;
    height: 0.25rem;
    border-radius: 50%;
    background: var(--color-gold);
    box-shadow: 0 0 0.6rem var(--color-gold);
    opacity: 0;
    transform: translateX(-50%) scale(0);
    transition:
        opacity 0.3s ease,
        transform 0.4s var(--ease-out-expo);
}

.site-header__link:hover,
.site-header__link.is-active {
    color: var(--color-text);
}

.site-header__link.is-active::after {
    opacity: 1;
    transform: translateX(-50%) scale(1);
}

.site-header__bar .site-header__cta {
    display: none;
}

.site-header__toggle {
    display: grid;
    place-items: center;
    width: 2.75rem;
    height: 2.75rem;
    margin-right: -0.6rem;
    padding: 0;
    border: 0;
    background: none;
    cursor: pointer;
}

.site-header__toggle svg {
    width: 1.4rem;
    height: 1.4rem;
}

.site-header__menu {
    position: fixed;
    inset: 0;
    z-index: -1;
    display: flex;
    padding-top: calc(var(--header-height) + env(safe-area-inset-top));
    padding-bottom: max(2rem, env(safe-area-inset-bottom));
    background:
        radial-gradient(circle at 80% 0%, rgb(236 200 130 / 0.12), transparent 50%),
        var(--color-night);
    overflow-y: auto;
}

.site-header__menu-nav {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 3rem;
    padding-block: clamp(2rem, 8vh, 4rem) 0;
}

.site-header__menu-links {
    display: grid;
}

.site-header__menu-item {
    border-bottom: 1px solid var(--color-line);
}

.site-header__menu-link {
    display: flex;
    align-items: baseline;
    gap: 1.25rem;
    padding: 1.15rem 0;
    font-family: var(--font-display);
    font-size: clamp(2rem, 9vw, 2.75rem);
    font-weight: 300;
    line-height: 1.1;
    color: var(--color-text-soft);
    transition: color 0.3s ease;
}

.site-header__menu-link.is-active {
    color: var(--color-text);
}

.site-header__menu-index {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    letter-spacing: 0.14em;
    color: var(--color-gold);
}

.site-header__menu-cta {
    width: 100%;
}

.menu-enter-active,
.menu-leave-active {
    transition: opacity 0.4s ease;
}

.menu-enter-from,
.menu-leave-to {
    opacity: 0;
}

.menu-enter-active .site-header__menu-item {
    transition:
        opacity 0.6s var(--ease-out-quart) var(--item-delay),
        transform 0.8s var(--ease-out-expo) var(--item-delay);
}

.menu-enter-from .site-header__menu-item {
    opacity: 0;
    transform: translateY(1rem);
}

@media (min-width: 60rem) {
    .site-header__nav {
        display: block;
    }

    .site-header__bar .site-header__cta {
        display: inline-flex;
    }

    .site-header__toggle {
        display: none;
    }
}

@media (prefers-reduced-motion: reduce) {
    .site-header__bar,
    .menu-enter-active .site-header__menu-item {
        transition: none;
        transform: none;
    }
}
</style>
