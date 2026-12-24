<script setup lang="ts">
interface Props {
    text: string;
    active?: boolean;
    delay?: number;
    stagger?: number;
}

interface Letter {
    char: string;
    delay: number;
}

const props = withDefaults(defineProps<Props>(), {
    active: true,
    delay: 200,
    stagger: 60,
});

const words = computed<Letter[][]>(() => {
    let order = 0;

    return props.text.split(' ').map((word) => {
        const letters = Array.from(word, (char) => ({
            char,
            delay: props.delay + order++ * props.stagger,
        }));

        order += 1;

        return letters;
    });
});
</script>

<template>
    <span class="reveal-text" :class="{ 'is-active': active }">
        <span class="reveal-text__label">{{ text }}</span>
        <span class="reveal-text__letters" aria-hidden="true">
            <template v-for="(word, wordIndex) in words" :key="wordIndex">
                <span class="reveal-text__word">
                    <span
                        v-for="(letter, letterIndex) in word"
                        :key="letterIndex"
                        class="reveal-text__letter"
                        :style="{ animationDelay: `${letter.delay}ms` }"
                        >{{ letter.char }}</span
                    >
                </span>
                {{ wordIndex < words.length - 1 ? ' ' : '' }}
            </template>
        </span>
    </span>
</template>

<style scoped>
.reveal-text__label {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
}

.reveal-text__word {
    display: inline-block;
    white-space: nowrap;
}

.reveal-text__letter {
    display: inline-block;
    opacity: 0;
}

.is-active .reveal-text__letter {
    animation: letter-in 1.6s var(--ease-out-expo) both;
}

@keyframes letter-in {
    0% {
        opacity: 0;
        filter: blur(14px);
        transform: translateY(0.28em) scale(1.08);
        color: var(--color-gold);
        text-shadow: 0 0 24px var(--color-gold);
    }

    45% {
        opacity: 1;
        color: var(--color-gold);
    }

    100% {
        opacity: 1;
        filter: blur(0);
        transform: none;
        color: inherit;
        text-shadow: 0 0 32px var(--color-gold-soft);
    }
}

@media (prefers-reduced-motion: reduce) {
    .reveal-text__letter,
    .is-active .reveal-text__letter {
        opacity: 1;
        animation: none;
    }
}
</style>
