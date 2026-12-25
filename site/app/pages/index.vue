<script setup lang="ts">
import { SEO } from '~/data/seo';

const { name, greeting } = useRecipient();
const siteUrl = useSiteUrl();

const description = computed(() =>
    name.value
        ? `${name.value}, esta mensagem de Natal foi preparada especialmente para você.`
        : SEO.description
);
const canonicalUrl = computed(() => `${siteUrl.value}/`);
const pageUrl = computed(() => buildRecipientUrl(canonicalUrl.value, name.value));
const imageUrl = computed(() => `${siteUrl.value}${SEO.image.path}`);

useSeoMeta({
    title: greeting,
    description,
    ogTitle: greeting,
    ogDescription: description,
    ogType: 'website',
    ogUrl: pageUrl,
    ogSiteName: SEO.siteName,
    ogLocale: SEO.locale,
    ogImage: imageUrl,
    ogImageSecureUrl: imageUrl,
    ogImageWidth: SEO.image.width,
    ogImageHeight: SEO.image.height,
    ogImageType: SEO.image.type,
    ogImageAlt: SEO.image.alt,
    twitterCard: 'summary_large_image',
    twitterTitle: greeting,
    twitterDescription: description,
    twitterImage: imageUrl,
    twitterImageAlt: SEO.image.alt,
});

useHead({
    link: [{ rel: 'canonical', href: canonicalUrl }],
});
</script>

<template>
    <HeroSection />
    <TogetherSection />
    <MeaningSection />
    <ShareSection />
</template>
