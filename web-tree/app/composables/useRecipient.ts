import type { LocationQueryValue } from 'vue-router';

const QUERY_KEY = 'para';
const MAX_LENGTH = 32;
const DISALLOWED_CHARACTERS = /[^\p{L}\p{M}\s'.-]/gu;
const LOWERCASE_PARTICLES = new Set(['da', 'das', 'de', 'do', 'dos', 'e']);

type QueryValue = LocationQueryValue | LocationQueryValue[] | undefined;

function capitalize(word: string, index: number): string {
    const lower = word.toLocaleLowerCase('pt-BR');

    if (index > 0 && LOWERCASE_PARTICLES.has(lower)) {
        return lower;
    }

    return lower.charAt(0).toLocaleUpperCase('pt-BR') + lower.slice(1);
}

function formatName(value: QueryValue): string {
    const raw = Array.isArray(value) ? value[0] : value;

    if (!raw) {
        return '';
    }

    return raw
        .replace(DISALLOWED_CHARACTERS, '')
        .replace(/\s+/g, ' ')
        .trim()
        .slice(0, MAX_LENGTH)
        .trim()
        .split(' ')
        .filter(Boolean)
        .map(capitalize)
        .join(' ');
}

export function useRecipient() {
    const route = useRoute();
    const name = computed(() => formatName(route.query[QUERY_KEY]));
    const greeting = computed(() => (name.value ? `Feliz Natal, ${name.value}!` : 'Feliz Natal'));

    return { name, greeting };
}
