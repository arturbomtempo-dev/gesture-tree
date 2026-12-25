<script setup lang="ts">
import { ArrowUpRight, Check, Copy, MessageCircle } from 'lucide-vue-next';

const MESSAGE_BODY = 'Preparei uma mensagem de Natal especial para você. Abra o link e veja:';

const siteUrl = useSiteUrl();
const recipient = ref('');

const name = computed(() => formatRecipientName(recipient.value));
const link = computed(() => buildRecipientUrl(`${siteUrl.value}/`, name.value));
const displayLink = computed(() => link.value.replace(/^https?:\/\//, ''));
const greeting = computed(() => (name.value ? `Feliz Natal, ${name.value}!` : 'Feliz Natal!'));
const message = computed(() => `${greeting.value} ${MESSAGE_BODY}\n${link.value}`);
const whatsappUrl = computed(() => `https://wa.me/?text=${encodeURIComponent(message.value)}`);

const { copy, copied } = useClipboard({ copiedDuring: 2400, legacy: true });

function copyMessage(): void {
    copy(message.value);
}
</script>

<template>
    <div class="card-builder">
        <label for="card-recipient" class="card-builder__label">Para quem é o cartão?</label>
        <input
            id="card-recipient"
            v-model="recipient"
            class="card-builder__input"
            type="text"
            placeholder="Nome de quem vai receber"
            :maxlength="RECIPIENT_MAX_LENGTH"
            autocomplete="off"
            autocapitalize="words"
            spellcheck="false"
            enterkeyhint="done"
        />

        <div class="card-builder__preview">
            <p class="card-builder__message">
                <span class="card-builder__greeting">{{ greeting }}</span>
                {{ MESSAGE_BODY }}
            </p>
            <a
                :href="link"
                class="card-builder__link"
                target="_blank"
                rel="noopener"
                title="Ver como fica o cartão"
            >
                <span class="card-builder__url">{{ displayLink }}</span>
                <ArrowUpRight />
            </a>
        </div>

        <div class="card-builder__actions">
            <BaseButton size="small" @click="copyMessage">
                <Check v-if="copied" />
                <Copy v-else />
                {{ copied ? 'Copiada' : 'Copiar' }}
                <span class="card-builder__wide">mensagem</span>
            </BaseButton>
            <BaseButton :href="whatsappUrl" variant="ghost" size="small" external>
                <MessageCircle />
                WhatsApp
            </BaseButton>
        </div>

        <p class="sr-only" aria-live="polite">
            {{ copied ? 'Mensagem copiada para a área de transferência' : '' }}
        </p>
    </div>
</template>

<style scoped>
.card-builder {
    display: grid;
    gap: 0.85rem;
    width: min(100%, 30rem);
    padding: clamp(1.15rem, 3vw, 1.5rem);
    border: 1px solid rgb(236 200 130 / 0.2);
    border-radius: var(--radius-large);
    background: rgb(5 7 16 / 0.7);
    box-shadow:
        0 2rem 4rem -2rem rgb(0 0 0 / 0.85),
        inset 0 1px 0 rgb(255 255 255 / 0.05);
    -webkit-backdrop-filter: blur(18px) saturate(140%);
    backdrop-filter: blur(18px) saturate(140%);
    text-align: left;
}

.card-builder__label {
    font-family: var(--font-mono);
    font-size: 0.66rem;
    font-weight: 700;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.card-builder__input {
    width: 100%;
    min-height: 2.9rem;
    padding: 0 1rem;
    border: 1px solid var(--color-line);
    border-radius: var(--radius-small);
    background: rgb(255 255 255 / 0.04);
    color: var(--color-text);
    font-family: var(--font-display);
    font-size: 1.05rem;
    outline: none;
    transition:
        border-color 0.3s ease,
        background-color 0.3s ease,
        box-shadow 0.3s ease;
}

.card-builder__input::placeholder {
    color: var(--color-muted);
    opacity: 0.8;
}

.card-builder__input:focus {
    border-color: var(--color-gold);
    background: rgb(255 255 255 / 0.06);
    box-shadow: 0 0 0 4px var(--color-gold-faint);
}

.card-builder__preview {
    display: grid;
    gap: 0.75rem;
    padding: 0.95rem 1rem 0.85rem;
    border: 1px solid var(--color-line);
    border-radius: var(--radius-small);
    background: rgb(255 255 255 / 0.025);
}

.card-builder__message {
    font-size: 0.9rem;
    line-height: 1.6;
    color: var(--color-text-soft);
}

.card-builder__greeting {
    font-weight: 500;
    color: var(--color-text);
}

.card-builder__link {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    min-width: 0;
    padding-top: 0.7rem;
    border-top: 1px solid var(--color-line);
    font-family: var(--font-mono);
    font-size: 0.76rem;
    color: var(--color-gold);
}

.card-builder__url {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

.card-builder__link svg {
    flex-shrink: 0;
    width: 0.9rem;
    height: 0.9rem;
    transition: transform 0.4s var(--ease-out-expo);
}

.card-builder__link:hover .card-builder__url {
    text-decoration: underline;
    text-underline-offset: 0.2em;
}

.card-builder__link:hover svg {
    transform: translate(0.1rem, -0.1rem);
}

.card-builder__actions {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.6rem;
    margin-top: 0.15rem;
}

.card-builder__actions > * {
    padding-inline: 0.75rem;
}

.card-builder__wide {
    display: none;
}

@media (min-width: 24rem) {
    .card-builder__wide {
        display: inline;
    }

    .card-builder__actions {
        grid-template-columns: 1.4fr 1fr;
    }
}
</style>
