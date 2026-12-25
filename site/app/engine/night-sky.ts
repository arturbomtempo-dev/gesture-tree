import { Snowfall, Starfield, createSkyCanvas } from './atmosphere';
import { getContext2d } from './canvas';
import { createRandom } from './random';

const MAX_STEP = 1 / 20;
const FADE_IN = 1.2;

interface Layers {
    sky: HTMLCanvasElement;
    starfield: Starfield;
    snowfall: Snowfall;
}

export class NightSkyScene {
    private readonly context: CanvasRenderingContext2D;
    private readonly random = createRandom(12);
    private layers: Layers | null = null;
    private clock = 0;
    private frameRequest = 0;
    private lastTime: number | null = null;

    constructor(private readonly canvas: HTMLCanvasElement) {
        this.context = getContext2d(canvas, { alpha: false });
    }

    resize(width: number, height: number, pixelRatio: number): void {
        if (width <= 0 || height <= 0) {
            return;
        }

        const deviceWidth = Math.round(width * pixelRatio);
        const deviceHeight = Math.round(height * pixelRatio);

        this.canvas.width = deviceWidth;
        this.canvas.height = deviceHeight;
        this.layers = {
            sky: createSkyCanvas(deviceWidth, deviceHeight),
            starfield: new Starfield(deviceWidth, deviceHeight, this.random, pixelRatio),
            snowfall: new Snowfall(deviceWidth, deviceHeight, this.random, pixelRatio, 120),
        };
        this.draw(this.snowFade);
    }

    start(): void {
        if (!this.frameRequest) {
            this.lastTime = null;
            this.frameRequest = requestAnimationFrame(this.tick);
        }
    }

    stop(): void {
        cancelAnimationFrame(this.frameRequest);
        this.frameRequest = 0;
    }

    renderStill(): void {
        this.draw(0);
    }

    private readonly tick = (time: number): void => {
        this.frameRequest = requestAnimationFrame(this.tick);

        const step = this.lastTime === null ? 0 : Math.min(MAX_STEP, (time - this.lastTime) / 1000);

        this.lastTime = time;
        this.clock += step;
        this.layers?.snowfall.update(step, this.clock);
        this.draw(this.snowFade);
    };

    private get snowFade(): number {
        return this.frameRequest ? Math.min(1, this.clock / FADE_IN) : 0;
    }

    private draw(snow: number): void {
        const { context, layers } = this;

        if (!layers) {
            return;
        }

        context.drawImage(layers.sky, 0, 0);
        layers.starfield.draw(context, this.clock, 1);

        if (snow > 0) {
            layers.snowfall.draw(context, snow);
        }
    }
}
