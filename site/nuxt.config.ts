export default defineNuxtConfig({
    compatibilityDate: '2025-07-15',
    devtools: { enabled: true },
    modules: ['@nuxt/fonts', '@vueuse/nuxt'],
    css: ['~/assets/css/main.css'],
    runtimeConfig: {
        public: {
            siteUrl: '',
        },
    },
    components: [{ path: '~/components', pathPrefix: false }],
    app: {
        head: {
            htmlAttrs: { lang: 'pt-BR' },
            meta: [
                {
                    name: 'viewport',
                    content: 'width=device-width, initial-scale=1, viewport-fit=cover',
                },
                { name: 'theme-color', content: '#02030a' },
                { name: 'color-scheme', content: 'dark' },
            ],
            link: [
                { rel: 'icon', type: 'image/svg+xml', href: '/favicon.svg' },
                { rel: 'apple-touch-icon', sizes: '180x180', href: '/apple-touch-icon.png' },
            ],
        },
    },
    fonts: {
        families: [
            { name: 'JetBrains Mono', weights: [400, 700] },
            { name: 'Fraunces', weights: [300, 400], styles: ['normal', 'italic'] },
            { name: 'Inter', weights: [400, 500] },
        ],
    },
    typescript: {
        tsConfig: {
            compilerOptions: {
                noUncheckedIndexedAccess: false,
            },
        },
    },
});
