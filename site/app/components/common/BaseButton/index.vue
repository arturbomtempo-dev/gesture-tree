<script setup lang="ts">
interface Props {
    href?: string;
    variant?: 'primary' | 'ghost';
    size?: 'medium' | 'small';
    external?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
    href: undefined,
    variant: 'primary',
    size: 'medium',
    external: false,
});

const attributes = computed(() => {
    if (!props.href) {
        return { type: 'button' };
    }

    return props.external
        ? { href: props.href, target: '_blank', rel: 'noopener noreferrer' }
        : { href: props.href };
});
</script>

<template>
    <component
        :is="href ? 'a' : 'button'"
        v-bind="attributes"
        class="button"
        :class="[`button--${variant}`, `button--${size}`]"
    >
        <slot />
    </component>
</template>

<style scoped>
.button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0.65rem;
    min-height: 3rem;
    padding: 0 1.6rem;
    border: 1px solid transparent;
    border-radius: 999px;
    font-family: var(--font-mono);
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    white-space: nowrap;
    cursor: pointer;
    transition:
        background-color 0.35s ease,
        border-color 0.35s ease,
        color 0.35s ease,
        box-shadow 0.45s ease,
        transform 0.45s var(--ease-out-expo);
}

.button:active {
    transform: scale(0.97);
}

.button :slotted(svg) {
    width: 1.05rem;
    height: 1.05rem;
    flex-shrink: 0;
}

.button--small {
    min-height: 2.5rem;
    padding: 0 1.15rem;
    font-size: 0.68rem;
}

.button--primary {
    background: var(--color-gold);
    color: var(--color-night);
    box-shadow: 0 0 0 0 rgb(236 200 130 / 0);
}

.button--primary:hover {
    background: var(--color-gold-bright);
    box-shadow: 0 0 2.5rem -0.25rem rgb(236 200 130 / 0.55);
}

.button--ghost {
    border-color: rgb(236 200 130 / 0.35);
    background: rgb(2 3 10 / 0.35);
    color: var(--color-text);
    -webkit-backdrop-filter: blur(10px);
    backdrop-filter: blur(10px);
}

.button--ghost:hover {
    border-color: var(--color-gold);
    color: var(--color-gold);
}

@media (hover: none) {
    .button--primary:hover {
        background: var(--color-gold);
        box-shadow: none;
    }

    .button--ghost:hover {
        border-color: rgb(236 200 130 / 0.35);
        color: var(--color-text);
    }
}
</style>
