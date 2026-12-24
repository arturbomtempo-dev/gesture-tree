export function createCanvas(width: number, height: number): HTMLCanvasElement {
    const canvas = document.createElement('canvas');

    canvas.width = Math.max(1, Math.ceil(width));
    canvas.height = Math.max(1, Math.ceil(height));

    return canvas;
}

export function getContext2d(
    canvas: HTMLCanvasElement,
    settings?: CanvasRenderingContext2DSettings
): CanvasRenderingContext2D {
    const context = canvas.getContext('2d', settings);

    if (!context) {
        throw new Error('Canvas 2D rendering is not supported in this browser.');
    }

    return context;
}
