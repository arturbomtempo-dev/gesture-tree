export function useSiteUrl() {
    const { siteUrl } = useRuntimeConfig().public;
    const origin = ref('');

    onMounted(() => {
        origin.value = window.location.origin;
    });

    return computed(() => (siteUrl || origin.value).replace(/\/+$/, ''));
}
