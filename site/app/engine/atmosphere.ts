import { createCanvas, getContext2d } from './canvas';
import { TAU } from './math';
import type { Random } from './random';

const SKY_TOP = [2, 3, 10] as const;
const SKY_BOTTOM = [10, 16, 34] as const;
const HAZE = [4, 14, 16] as const;

export function createSkyCanvas(width: number, height: number): HTMLCanvasElement {
    const canvas = createCanvas(width, height);
    const context = getContext2d(canvas, { alpha: false });
    const base = context.createLinearGradient(0, 0, 0, height);

    for (let stop = 0; stop <= 1; stop += 0.125) {
        const amount = stop ** 1.3;
        const [red, green, blue] = SKY_TOP.map((top, channel) =>
            Math.round(top + (SKY_BOTTOM[channel] - top) * amount)
        );

        base.addColorStop(stop, `rgb(${red} ${green} ${blue})`);
    }

    context.fillStyle = base;
    context.fillRect(0, 0, width, height);

    const reach = 2.5;
    const haze = context.createRadialGradient(0, 0, 0, 0, 0, reach);

    for (let stop = 0; stop <= 1; stop += 0.1) {
        const falloff = Math.exp(-((stop * reach) ** 2));
        const [red, green, blue] = HAZE.map((channel) => Math.round(channel * falloff));

        haze.addColorStop(stop, `rgb(${red} ${green} ${blue})`);
    }

    context.globalCompositeOperation = 'lighter';
    context.translate(width / 2, height * 0.45);
    context.scale(width * 0.275, height * 0.35);
    context.fillStyle = haze;
    context.fillRect(-reach, -reach, reach * 2, reach * 2);

    return canvas;
}

export class Starfield {
    private readonly x: Float32Array;
    private readonly y: Float32Array;
    private readonly large: Uint8Array;
    private readonly phase: Float32Array;
    private readonly speed: Float32Array;
    private readonly base: Float32Array;

    constructor(
        width: number,
        height: number,
        random: Random,
        private readonly pixelRatio: number,
        count = 260
    ) {
        this.x = Float32Array.from({ length: count }, () => random.next() * width);
        this.y = Float32Array.from({ length: count }, () => random.next() ** 1.4 * height * 0.9);
        this.large = Uint8Array.from({ length: count }, () => (random.next() < 0.12 ? 1 : 0));
        this.phase = Float32Array.from({ length: count }, () => random.next() * TAU);
        this.speed = Float32Array.from({ length: count }, () => random.range(0.6, 2.2));
        this.base = Float32Array.from({ length: count }, () => random.range(0.25, 0.9));
    }

    draw(context: CanvasRenderingContext2D, clock: number, fade: number): void {
        const unit = this.pixelRatio;

        for (let index = 0; index < this.x.length; index++) {
            const twinkle = 0.55 + 0.45 * Math.sin(clock * this.speed[index] + this.phase[index]);
            const level = this.base[index] * twinkle * fade;
            const value = Math.round(255 * level);

            if (value < 8) {
                continue;
            }

            const x = this.x[index];
            const y = this.y[index];

            context.fillStyle = `rgb(${Math.round(value * 0.85)} ${Math.round(value * 0.9)} ${value})`;

            if (!this.large[index]) {
                context.fillRect(x, y, unit, unit);
                continue;
            }

            context.beginPath();
            context.arc(x, y, 1.3 * unit, 0, TAU);
            context.fill();

            if (level > 0.6) {
                const dim = Math.round(value / 3);

                context.fillStyle = `rgb(${dim} ${dim} ${Math.round(value / 2)})`;
                context.fillRect(x - 4 * unit, y, 8 * unit, unit);
                context.fillRect(x, y - 4 * unit, unit, 8 * unit);
            }
        }
    }
}

const FLAKE_LEVELS = 8;

export class Snowfall {
    private readonly x: Float32Array;
    private readonly y: Float32Array;
    private readonly depth: Float32Array;
    private readonly phase: Float32Array;
    private sprites: HTMLCanvasElement[] = [];

    constructor(
        private width: number,
        private height: number,
        private readonly random: Random,
        private pixelRatio: number,
        count = 170
    ) {
        this.x = Float32Array.from({ length: count }, () => random.next() * width);
        this.y = Float32Array.from({ length: count }, () => random.next() * height);
        this.depth = Float32Array.from({ length: count }, () => random.next() ** 1.5);
        this.phase = Float32Array.from({ length: count }, () => random.next() * TAU);
        this.sprites = this.createSprites();
    }

    resize(width: number, height: number, pixelRatio: number): void {
        const scaleX = width / this.width;
        const scaleY = height / this.height;

        for (let index = 0; index < this.x.length; index++) {
            this.x[index] *= scaleX;
            this.y[index] *= scaleY;
        }

        this.width = width;
        this.height = height;
        this.pixelRatio = pixelRatio;
        this.sprites = this.createSprites();
    }

    update(step: number, clock: number): void {
        const unit = this.pixelRatio;

        for (let index = 0; index < this.x.length; index++) {
            const depth = this.depth[index];

            this.y[index] += (18 + 70 * depth) * unit * step;
            this.x[index] +=
                Math.sin(clock * 0.8 + this.phase[index]) * (6 + 14 * depth) * unit * step;

            if (this.y[index] > this.height + 6 * unit) {
                this.y[index] = -6 * unit;
                this.x[index] = this.random.next() * this.width;
            }

            this.x[index] = ((this.x[index] % this.width) + this.width) % this.width;
        }
    }

    draw(context: CanvasRenderingContext2D, fade: number): void {
        if (fade <= 0.02) {
            return;
        }

        context.globalAlpha = Math.min(1, fade);

        for (let index = 0; index < this.x.length; index++) {
            const level = Math.min(FLAKE_LEVELS - 1, Math.floor(this.depth[index] * FLAKE_LEVELS));
            const sprite = this.sprites[level];
            const half = sprite.width / 2;

            context.drawImage(sprite, this.x[index] - half, this.y[index] - half);
        }

        context.globalAlpha = 1;
    }

    private createSprites(): HTMLCanvasElement[] {
        return Array.from({ length: FLAKE_LEVELS }, (_, level) => {
            const depth = (level + 0.5) / FLAKE_LEVELS;
            const radius = Math.max(1, (0.6 + 2 * depth) * this.pixelRatio);
            const size = Math.ceil(radius * 2 + 2);
            const value = Math.round(90 + 150 * depth);
            const sprite = createCanvas(size, size);
            const context = getContext2d(sprite);

            context.fillStyle = `rgb(${Math.round(value * 0.9)} ${Math.round(value * 0.95)} ${value})`;
            context.beginPath();
            context.arc(size / 2, size / 2, radius, 0, TAU);
            context.fill();

            return sprite;
        });
    }
}
