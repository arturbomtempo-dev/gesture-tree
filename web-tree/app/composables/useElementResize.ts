import type { Ref } from 'vue';

export function useElementResize(
    target: Readonly<Ref<HTMLElement | null>>,
    onResize: (width: number, height: number) => void
): void {
    watch(
        target,
        (element, _, onCleanup) => {
            if (!element) {
                return;
            }

            const observer = new ResizeObserver(([entry]) => {
                if (entry) {
                    onResize(entry.contentRect.width, entry.contentRect.height);
                }
            });

            observer.observe(element);
            onCleanup(() => observer.disconnect());
        },
        { immediate: true, flush: 'post' }
    );
}
