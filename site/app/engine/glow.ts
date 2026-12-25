import { createCanvas, getContext2d } from './canvas';
import { clamp01 } from './math';

const SIZE = 64;
const LEVELS = 15;
const MAX_INTENSITY = 2;

export class GlowSprites {
    private readonly falloff = new Float32Array(SIZE * SIZE);
    private readonly cache = new Map<number, HTMLCanvasElement>();

    constructor() {
        for (let row = 0; row < SIZE; row++) {
            for (let column = 0; column < SIZE; column++) {
                const x = (column / (SIZE - 1)) * 2 - 1;
                const y = (row / (SIZE - 1)) * 2 - 1;
                const distance = Math.hypot(x, y);
                const halo = clamp01(1 - distance) ** 2.2 * 0.85;
                const core = Math.exp(-((distance * 5.5) ** 2)) * 0.6;

                this.falloff[row * SIZE + column] = clamp01(halo + core);
            }
        }
    }

    draw(
        context: CanvasRenderingContext2D,
        x: number,
        y: number,
        radiusX: number,
        radiusY: number,
        red: number,
        green: number,
        blue: number
    ): void {
        const peak = Math.max(red, green, blue);

        if (peak < 0.004 || radiusX < 1 || radiusY < 1) {
            return;
        }

        const sprite = this.sprite(red / peak, green / peak, blue / peak);

        for (let intensity = Math.min(peak, MAX_INTENSITY); intensity > 0; intensity -= 1) {
            context.globalAlpha = Math.min(1, intensity);
            context.drawImage(sprite, x - radiusX, y - radiusY, radiusX * 2, radiusY * 2);
        }

        context.globalAlpha = 1;
    }

    private sprite(red: number, green: number, blue: number): HTMLCanvasElement {
        const r = Math.round(red * LEVELS);
        const g = Math.round(green * LEVELS);
        const b = Math.round(blue * LEVELS);
        const key = (r << 8) | (g << 4) | b;
        const cached = this.cache.get(key);

        if (cached) {
            return cached;
        }

        const canvas = createCanvas(SIZE, SIZE);
        const context = getContext2d(canvas);
        const image = context.createImageData(SIZE, SIZE);

        for (let index = 0; index < this.falloff.length; index++) {
            const value = this.falloff[index] * (255 / LEVELS);

            image.data[index * 4] = r * value;
            image.data[index * 4 + 1] = g * value;
            image.data[index * 4 + 2] = b * value;
            image.data[index * 4 + 3] = 255;
        }

        context.putImageData(image, 0, 0);
        this.cache.set(key, canvas);

        return canvas;
    }
}
