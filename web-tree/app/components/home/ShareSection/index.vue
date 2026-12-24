<script setup lang="ts">
import { Check, MessageCircle, Share2 } from 'lucide-vue-next';

const SHARE_TEXT = 'O Natal é tempo de amor, família e esperança. Isto é para você: Feliz Natal!';

const { greeting } = useRecipient();
const section = useTemplateRef<HTMLElement>('section');
const pageUrl = ref('');
const seen = ref(false);
const visible = useElementVisibility(section, { threshold: 0.35 });

const { share, isSupported } = useShare(
    computed(() => ({ title: 'Feliz Natal', text: SHARE_TEXT, url: pageUrl.value }))
);
const { copy, copied } = useClipboard({ copiedDuring: 2400, legacy: true });
const mounted = useMounted();
const canShare = computed(() => mounted.value && isSupported.value);

const whatsappUrl = computed(
    () => `https://wa.me/?text=${encodeURIComponent(`${SHARE_TEXT} ${pageUrl.value}`.trim())}`
);

const shareLabel = computed(() => {
    if (copied.value) {
        return 'Link copiado';
    }

    return canShare.value ? 'Compartilhar página' : 'Copiar link';
});

async function handleShare(): Promise<void> {
    if (canShare.value) {
        await share().catch(() => undefined);
        return;
    }

    await copy(pageUrl.value);
}

watch(visible, (isVisible) => {
    if (isVisible) {
        seen.value = true;
    }
});

onMounted(() => {
    pageUrl.value = `${window.location.origin}${window.location.pathname}`;
});
</script>

<template>
    <section
        id="share"
        ref="section"
        class="share section"
        :class="{ 'is-seen': seen }"
        aria-labelledby="share-title"
    >
        <picture class="share__media">
            <source
                media="(max-width: 47.99rem)"
                srcset="
                    /images/couple-portrait-600.webp 600w,
                    /images/couple-portrait-900.webp 900w
                "
                sizes="100vw"
            />
            <img
                class="share__image"
                src="/images/couple-1440.webp"
                srcset="/images/couple-1440.webp 1440w, /images/couple-2400.webp 2400w"
                sizes="100vw"
                width="2400"
                height="1600"
                alt=""
                loading="lazy"
                decoding="async"
            />
        </picture>
        <div class="share__shade" aria-hidden="true" />

        <div class="share__content container">
            <span class="share__star" aria-hidden="true" />
            <p class="share__eyebrow">Passe a luz adiante</p>
            <h2 id="share-title" class="share__title">
                <RevealText :text="greeting" :active="seen" :delay="250" />
            </h2>
            <p v-reveal="300" class="share__text">
                O Natal cresce quando é compartilhado. Envie esta página para alguém que você ama e
                deseje um Feliz Natal, onde quer que essa pessoa esteja esta noite.
            </p>
            <div v-reveal="450" class="share__actions">
                <BaseButton @click="handleShare">
                    <Check v-if="copied" />
                    <Share2 v-else />
                    {{ shareLabel }}
                </BaseButton>
                <BaseButton :href="whatsappUrl" variant="ghost" external>
                    <MessageCircle />
                    Enviar no WhatsApp
                </BaseButton>
            </div>
            <p class="sr-only" aria-live="polite">
                {{ copied ? 'Link copiado para a área de transferência' : '' }}
            </p>
        </div>
    </section>
</template>

<style scoped>
.share {
    display: grid;
    align-items: center;
    min-height: min(100svh, 56rem);
    overflow: hidden;
    isolation: isolate;
    text-align: center;
}

.share__media {
    position: absolute;
    inset: 0;
    z-index: -2;
}

.share__image {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.share__shade {
    position: absolute;
    inset: 0;
    z-index: -1;
    background:
        radial-gradient(ellipse 65% 50% at 50% 50%, rgb(2 3 10 / 0.6), transparent 80%),
        linear-gradient(
            180deg,
            var(--color-night) 0%,
            rgb(2 3 10 / 0.35) 30%,
            rgb(2 3 10 / 0.4) 70%,
            var(--color-night) 100%
        );
}

.share__content {
    display: grid;
    justify-items: center;
    gap: clamp(1.25rem, 3vh, 1.75rem);
}

.share__star {
    width: 0.45rem;
    height: 0.45rem;
    margin-bottom: 1rem;
    border-radius: 50%;
    background: var(--color-gold);
    box-shadow:
        0 0 12px 3px rgb(236 200 130 / 0.7),
        0 0 56px 18px rgb(236 200 130 / 0.22);
    opacity: 0;
    transform: scale(5);
}

.is-seen .share__star {
    animation:
        star-settle 1.8s var(--ease-out-expo) forwards,
        star-breathe 3.6s ease-in-out 1.8s infinite;
}

.share__eyebrow {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.32em;
    text-transform: uppercase;
    color: var(--color-gold);
    opacity: 0;
    transition: opacity 1s ease 0.2s;
}

.is-seen .share__eyebrow {
    opacity: 1;
}

.share__title {
    font-family: var(--font-display);
    font-size: clamp(3.1rem, 12vw, 9rem);
    font-weight: 300;
    line-height: 1;
    letter-spacing: -0.025em;
}

.share__text {
    max-width: 32rem;
    font-size: clamp(1.02rem, 1.6vw, 1.15rem);
    line-height: 1.75;
    color: var(--color-text-soft);
    text-wrap: balance;
}

.share__actions {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 0.85rem;
    margin-top: 0.75rem;
}

@keyframes star-settle {
    from {
        opacity: 0;
        transform: scale(5);
    }

    to {
        opacity: 1;
        transform: scale(1);
    }
}

@keyframes star-breathe {
    0%,
    100% {
        opacity: 1;
        transform: scale(1);
    }

    50% {
        opacity: 0.6;
        transform: scale(0.8);
    }
}

@media (max-width: 29.99rem) {
    .share__actions {
        flex-direction: column;
        width: 100%;
    }

    .share__actions > * {
        width: 100%;
    }
}

@media (prefers-reduced-motion: reduce) {
    .share__star,
    .is-seen .share__star {
        opacity: 1;
        transform: none;
        animation: none;
    }

    .share__eyebrow {
        opacity: 1;
    }
}
</style>
