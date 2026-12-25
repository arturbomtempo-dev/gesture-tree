export function useSiteUrl() {
    const { siteUrl } = useRuntimeConfig().public;
    const requestUrl = useRequestURL();

    return computed(() => (siteUrl || requestUrl.origin).replace(/\/+$/, ''));
}
