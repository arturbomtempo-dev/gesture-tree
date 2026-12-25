<script setup lang="ts">
const { finished } = useIntro();

useHead({
    htmlAttrs: {
        class: computed(() => (finished.value ? '' : 'is-locked')),
    },
});
</script>

<template>
    <div class="site">
        <NightSky class="site__sky" />
        <div class="site__vignette" aria-hidden="true" />
        <SiteHeader />
        <main class="site__content">
            <slot />
        </main>
        <SiteFooter />
        <Transition name="intro">
            <TreeIntro v-if="!finished" />
        </Transition>
    </div>
</template>

<style scoped>
.site {
    position: relative;
    min-height: 100dvh;
    isolation: isolate;
}

.site__sky {
    position: fixed;
    inset: 0;
    z-index: -2;
}

.site__vignette {
    position: fixed;
    inset: 0;
    z-index: -1;
    pointer-events: none;
    background: radial-gradient(ellipse at center, transparent 45%, rgb(0 0 0 / 0.55) 100%);
}

.site__content {
    position: relative;
}

.intro-leave-active {
    transition: opacity 0.6s ease;
}

.intro-leave-to {
    opacity: 0;
}
</style>
