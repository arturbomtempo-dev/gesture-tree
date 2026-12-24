<script setup lang="ts">
const TITLE = 'Feliz Natal';
const DESCRIPTION =
    'O Natal é tempo de amor, família e esperança. Descubra o verdadeiro sentido do Natal, de uma árvore feita de luz até a história de Belém.';

useSeoMeta({
    title: TITLE,
    description: DESCRIPTION,
    ogTitle: TITLE,
    ogDescription: DESCRIPTION,
    ogType: 'website',
    twitterCard: 'summary_large_image',
});
</script>

<template>
    <HeroSection />
    <TogetherSection />
    <MeaningSection />
    <ShareSection />
</template>
