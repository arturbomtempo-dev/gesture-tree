export function useActiveSection(ids: readonly string[]) {
    const active = ref(ids[0] ?? '');

    let observer: IntersectionObserver | null = null;

    onMounted(() => {
        observer = new IntersectionObserver(
            (entries) => {
                for (const entry of entries) {
                    if (entry.isIntersecting) {
                        active.value = entry.target.id;
                    }
                }
            },
            { rootMargin: '-45% 0px -50% 0px' }
        );

        for (const id of ids) {
            const element = document.getElementById(id);

            if (element) {
                observer.observe(element);
            }
        }
    });

    onBeforeUnmount(() => {
        observer?.disconnect();
        observer = null;
    });

    return readonly(active);
}
