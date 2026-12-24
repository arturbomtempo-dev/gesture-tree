export function useRecipient() {
    const route = useRoute();
    const name = computed(() => formatRecipientName(route.query[RECIPIENT_QUERY_KEY]));
    const greeting = computed(() => buildGreeting(name.value));

    return { name, greeting };
}
