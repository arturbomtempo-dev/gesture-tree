<script setup lang="ts">
import { ArrowUpRight, Check, Copy, MessageCircle } from 'lucide-vue-next';

const MESSAGE_BODY = 'Preparei uma mensagem de Natal especial para você. Abra o link e veja:';

const recipient = ref('');
const baseUrl = ref('');

const name = computed(() => formatRecipientName(recipient.value));
const link = computed(() => buildRecipientUrl(baseUrl.value, name.value));
const greeting = computed(() => (name.value ? `Feliz Natal, ${name.value}!` : 'Feliz Natal!'));
const message = computed(() => `${greeting.value} ${MESSAGE_BODY}\n${link.value}`);
const whatsappUrl = computed(() => `https://wa.me/?text=${encodeURIComponent(message.value)}`);
const previewLabel = computed(() =>
    name.value ? `Ver o cartão de ${name.value}` : 'Ver como fica o cartão'
);

const { copy, copied } = useClipboard({ copiedDuring: 2400, legacy: true });

function copyMessage(): void {
    copy(message.value);
}

onMounted(() => {
    baseUrl.value = `${window.location.origin}${window.location.pathname}`;
});
</script>

<template>
    <div class="card-builder">
        <div class="card-builder__field">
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
                aria-describedby="card-recipient-hint"
            />
            <p id="card-recipient-hint" class="card-builder__hint">
                Deixe em branco para enviar sem nome.
            </p>
        </div>

        <figure class="card-builder__preview">
            <figcaption class="card-builder__preview-label">Mensagem pronta para enviar</figcaption>
            <p class="card-builder__message">
                <span class="card-builder__greeting">{{ greeting }}</span>
                {{ MESSAGE_BODY }}
                <span class="card-builder__link">{{ link }}</span>
            </p>
        </figure>

        <div class="card-builder__actions">
            <BaseButton @click="copyMessage">
                <Check v-if="copied" />
                <Copy v-else />
                {{ copied ? 'Mensagem copiada' : 'Copiar mensagem' }}
            </BaseButton>
            <BaseButton :href="whatsappUrl" variant="ghost" external>
                <MessageCircle />
                Enviar no WhatsApp
            </BaseButton>
        </div>

        <a :href="link" class="card-builder__open" target="_blank" rel="noopener">
            {{ previewLabel }}
            <ArrowUpRight />
        </a>

        <p class="sr-only" aria-live="polite">
            {{ copied ? 'Mensagem copiada para a área de transferência' : '' }}
        </p>
    </div>
</template>

<style scoped>
.card-builder {
    display: grid;
    gap: 1.5rem;
    width: min(100%, 36rem);
    padding: clamp(1.25rem, 4vw, 2rem);
    border: 1px solid rgb(236 200 130 / 0.22);
    border-radius: var(--radius-large);
    background: rgb(5 7 16 / 0.72);
    box-shadow:
        0 2.5rem 5rem -2rem rgb(0 0 0 / 0.85),
        inset 0 1px 0 rgb(255 255 255 / 0.05);
    -webkit-backdrop-filter: blur(18px) saturate(140%);
    backdrop-filter: blur(18px) saturate(140%);
    text-align: left;
}

.card-builder__field {
    display: grid;
    gap: 0.6rem;
}

.card-builder__label,
.card-builder__preview-label {
    font-family: var(--font-mono);
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: var(--color-gold);
}

.card-builder__input {
    width: 100%;
    min-height: 3.25rem;
    padding: 0 1.1rem;
    border: 1px solid var(--color-line);
    border-radius: var(--radius-small);
    background: rgb(255 255 255 / 0.04);
    color: var(--color-text);
    font-family: var(--font-display);
    font-size: 1.15rem;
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

.card-builder__hint {
    font-size: 0.82rem;
    color: var(--color-muted);
}

.card-builder__preview {
    display: grid;
    gap: 0.85rem;
    padding: 1.1rem 1.25rem;
    border-left: 1px solid var(--color-gold);
    border-radius: 0 var(--radius-small) var(--radius-small) 0;
    background: rgb(236 200 130 / 0.05);
}

.card-builder__message {
    font-size: 0.98rem;
    line-height: 1.7;
    color: var(--color-text-soft);
}

.card-builder__greeting {
    font-weight: 500;
    color: var(--color-text);
}

.card-builder__link {
    display: block;
    margin-top: 0.35rem;
    font-family: var(--font-mono);
    font-size: 0.8rem;
    color: var(--color-gold);
    overflow-wrap: anywhere;
}

.card-builder__actions {
    display: grid;
    gap: 0.75rem;
}

.card-builder__open {
    display: inline-flex;
    align-items: center;
    justify-self: center;
    gap: 0.4rem;
    min-height: 2.5rem;
    font-family: var(--font-mono);
    font-size: 0.7rem;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--color-muted);
    transition: color 0.3s ease;
}

.card-builder__open svg {
    width: 0.95rem;
    height: 0.95rem;
}

.card-builder__open:hover {
    color: var(--color-gold);
}

@media (min-width: 36rem) {
    .card-builder__actions {
        grid-template-columns: 1fr 1fr;
    }
}
</style>
