<script setup lang="ts">
interface Props {
    words: readonly string[];
    active?: boolean;
    interval?: number;
}

const props = withDefaults(defineProps<Props>(), {
    active: true,
    interval: 2600,
});

const index = ref(0);
const current = computed(() => props.words[index.value % props.words.length]);
const label = computed(() =>
    new Intl.ListFormat('pt-BR', { type: 'conjunction' }).format(props.words)
);

const { pause, resume } = useIntervalFn(
    () => index.value++,
    () => props.interval,
    {
        immediate: false,
    }
);

watch(
    () => props.active,
    (active) => (active ? resume() : pause()),
    { immediate: true }
);
</script>

<template>
    <span class="rotating-word">
        <span class="sr-only">{{ label }}</span>
        <span class="rotating-word__track" aria-hidden="true">
            <Transition name="word" mode="out-in">
                <span :key="current" class="rotating-word__item">{{ current }}</span>
            </Transition>
        </span>
    </span>
</template>

<style scoped>
.rotating-word__track {
    display: inline-block;
}

.rotating-word__item {
    display: inline-block;
}

.word-enter-active {
    transition:
        opacity 0.7s var(--ease-out-quart),
        transform 0.9s var(--ease-out-expo),
        filter 0.7s var(--ease-out-quart);
}

.word-leave-active {
    transition:
        opacity 0.35s ease,
        transform 0.35s ease,
        filter 0.35s ease;
}

.word-enter-from {
    opacity: 0;
    filter: blur(10px);
    transform: translateY(0.35em);
}

.word-leave-to {
    opacity: 0;
    filter: blur(8px);
    transform: translateY(-0.25em);
}

@media (prefers-reduced-motion: reduce) {
    .word-enter-active,
    .word-leave-active {
        transition: opacity 0.3s ease;
    }

    .word-enter-from,
    .word-leave-to {
        filter: none;
        transform: none;
    }
}
</style>
