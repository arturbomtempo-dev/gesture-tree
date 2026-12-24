import type { LocationQueryValue } from 'vue-router';

export const RECIPIENT_QUERY_KEY = 'para';
export const RECIPIENT_MAX_LENGTH = 32;

const DISALLOWED_CHARACTERS = /[^\p{L}\p{M}\s'.-]/gu;
const LOWERCASE_PARTICLES = new Set(['da', 'das', 'de', 'do', 'dos', 'e']);

type RecipientValue = LocationQueryValue | LocationQueryValue[] | undefined;

function capitalize(word: string, index: number): string {
    const lower = word.toLocaleLowerCase('pt-BR');

    if (index > 0 && LOWERCASE_PARTICLES.has(lower)) {
        return lower;
    }

    return lower.charAt(0).toLocaleUpperCase('pt-BR') + lower.slice(1);
}

export function formatRecipientName(value: RecipientValue): string {
    const raw = Array.isArray(value) ? value[0] : value;

    if (!raw) {
        return '';
    }

    return raw
        .replace(DISALLOWED_CHARACTERS, '')
        .replace(/\s+/g, ' ')
        .trim()
        .slice(0, RECIPIENT_MAX_LENGTH)
        .trim()
        .split(' ')
        .filter(Boolean)
        .map(capitalize)
        .join(' ');
}

export function buildGreeting(name: string): string {
    return name ? `Feliz Natal, ${name}!` : 'Feliz Natal';
}

export function buildRecipientUrl(baseUrl: string, name: string): string {
    if (!name) {
        return baseUrl;
    }

    const query = new URLSearchParams({ [RECIPIENT_QUERY_KEY]: name });

    return `${baseUrl}?${query.toString()}`;
}
