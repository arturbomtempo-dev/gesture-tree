const MAX_PIXEL_RATIO = 2;
const FONT_TIMEOUT = 2000;

export const getPixelRatio = (): number => Math.min(MAX_PIXEL_RATIO, window.devicePixelRatio || 1);

export const prefersReducedMotion = (): boolean =>
    window.matchMedia('(prefers-reduced-motion: reduce)').matches;

export const readCssVariable = (name: string, fallback: string): string =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;

export async function loadFont(family: string, weight = 700): Promise<void> {
    const loading = document.fonts.load(`${weight} 16px ${family}`).then(
        () => undefined,
        () => undefined
    );
    const timeout = new Promise<void>((resolve) => setTimeout(resolve, FONT_TIMEOUT));

    await Promise.race([loading, timeout]);
}

export function waitForIdle(timeout: number): Promise<void> {
    return new Promise((resolve) => {
        if ('requestIdleCallback' in window) {
            window.requestIdleCallback(() => resolve(), { timeout });
            return;
        }

        requestAnimationFrame(() => setTimeout(resolve, 0));
    });
}
