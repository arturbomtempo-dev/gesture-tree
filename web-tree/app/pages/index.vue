<script setup lang="ts">
const TITLE = 'Merry Christmas';
const DESCRIPTION =
    'Christmas is a time for love, family and hope. Discover the true meaning of Christmas, from a tree made of light to the story of Bethlehem.';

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
