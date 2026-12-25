<script setup lang="ts">
const DESCRIPTION =
    'O Natal é tempo de amor, família e esperança. Descubra o verdadeiro sentido do Natal, de uma árvore feita de luz até a história de Belém.';

const { name, greeting } = useRecipient();

const description = computed(() =>
    name.value
        ? `${name.value}, esta mensagem de Natal foi preparada especialmente para você.`
        : DESCRIPTION
);

useSeoMeta({
    title: greeting,
    description,
    ogTitle: greeting,
    ogDescription: description,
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
