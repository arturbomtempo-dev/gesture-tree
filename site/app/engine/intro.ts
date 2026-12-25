import { Snowfall, Starfield, createSkyCanvas } from './atmosphere';
import { getContext2d } from './canvas';
import { clamp01, easeInOutSine, lerp } from './math';
import { AdaptiveQuality, isConstrainedDevice } from './quality';
import { createRandom } from './random';
import { TreeRenderer } from './renderer';
import { Tree, buildScene } from './scene';
import { Shockwave } from './shockwave';
import { Timeline } from './timeline';
import { createCamera, fitView, project, treeCellArea, type View } from './view';

export interface RevealFrame {
    x: number;
    y: number;
    radius: number;
    feather: number;
}

export interface IntroOptions {
    fontFamily: string;
    onRevealStart: () => void;
    onReveal: (frame: RevealFrame) => void;
    onComplete: () => void;
}

interface Atmosphere {
    sky: HTMLCanvasElement;
    starfield: Starfield;
    snowfall: Snowfall;
}

interface Viewport {
    width: number;
    height: number;
    pixelRatio: number;
}

const MAX_STEP = 1 / 20;
const BLOOM_DOWNSCALE = 6;
const CHARGE_TIME = 0.9;
const STAR_FADE_IN = 1.5;
const IDLE_SPIN = 0.32;
const BUILD_SPIN = 0.55;
const START_YAW = 0.6;
const START_PITCH = 0.42;
const END_PITCH = 0.24;
const STAR_SEED = 25;
const SNOW_SEED = 31;
const REFERENCE_TREE_CELLS = 6400;

export class ChristmasTreeIntro {
    private readonly context: CanvasRenderingContext2D;
    private readonly bloomContext: CanvasRenderingContext2D;
    private readonly quality = new AdaptiveQuality(isConstrainedDevice());
    private renderer: TreeRenderer | null = null;
    private viewport: Viewport | null = null;
    private view: View | null = null;
    private atmosphere: Atmosphere | null = null;
    private shockwave: Shockwave | null = null;
    private story = 0;
    private clock = 0;
    private yaw = START_YAW;
    private burstAt: number = Timeline.burst;
    private frameRequest = 0;
    private lastTime: number | null = null;
    private completed = false;

    constructor(
        private readonly canvas: HTMLCanvasElement,
        private readonly bloom: HTMLCanvasElement,
        private readonly options: IntroOptions
    ) {
        this.context = getContext2d(canvas, { alpha: false });
        this.bloomContext = getContext2d(bloom, { alpha: false });
        this.bloomContext.imageSmoothingQuality = 'medium';
    }

    resize(width: number, height: number, pixelRatio: number): void {
        if (width <= 0 || height <= 0) {
            return;
        }

        this.viewport = { width, height, pixelRatio };
        this.applyViewport(this.viewport);
    }

    start(): void {
        if (!this.frameRequest && !this.completed) {
            this.frameRequest = requestAnimationFrame(this.tick);
        }
    }

    skip(): void {
        if (!this.shockwave) {
            this.burstAt = Math.min(this.burstAt, this.story);
        }
    }

    destroy(): void {
        cancelAnimationFrame(this.frameRequest);
        this.frameRequest = 0;
    }

    private applyViewport({ width, height, pixelRatio }: Viewport): void {
        const view = fitView(width, height, Math.min(pixelRatio, this.quality.resolution));

        this.view = view;
        this.canvas.width = view.width;
        this.canvas.height = view.height;
        this.bloom.width = Math.ceil(view.width / BLOOM_DOWNSCALE);
        this.bloom.height = Math.ceil(view.height / BLOOM_DOWNSCALE);
        this.bloom.style.display = this.quality.bloomEnabled ? '' : 'none';
        this.atmosphere = this.createAtmosphere(view);
        this.renderer ??= new TreeRenderer(
            buildScene(treeCellArea(view) / REFERENCE_TREE_CELLS),
            this.options.fontFamily
        );
        this.renderer.resize(view);

        if (this.shockwave) {
            this.shockwave = this.createShockwave(view, this.shockwave.elapsed);
        }

        this.draw();
    }

    private createAtmosphere(view: View): Atmosphere {
        const { width, height, pixelRatio } = view;
        const snowfall = this.atmosphere?.snowfall;

        if (snowfall) {
            snowfall.resize(width, height, pixelRatio);
        }

        return {
            sky: createSkyCanvas(width, height),
            starfield: new Starfield(width, height, createRandom(STAR_SEED), pixelRatio),
            snowfall: snowfall ?? new Snowfall(width, height, createRandom(SNOW_SEED), pixelRatio),
        };
    }

    private readonly tick = (time: number): void => {
        this.frameRequest = requestAnimationFrame(this.tick);

        const elapsed = this.lastTime === null ? 0 : time - this.lastTime;
        const step = Math.min(MAX_STEP, elapsed / 1000);

        this.lastTime = time;

        if (elapsed > 0 && this.quality.record(elapsed) && this.viewport) {
            this.applyViewport(this.viewport);
        }

        this.advance(step);
        this.draw();

        if (this.shockwave?.finished && !this.completed) {
            this.completed = true;
            this.destroy();
            this.options.onComplete();
        }
    };

    private advance(step: number): void {
        this.story += step;
        this.clock += step;
        this.yaw += (IDLE_SPIN + BUILD_SPIN * this.buildActivity) * step;
        this.atmosphere?.snowfall.update(step, this.clock);

        if (!this.shockwave && this.view && this.story >= this.burstAt) {
            this.shockwave = this.createShockwave(this.view, 0);
            this.options.onRevealStart();
        }

        if (this.shockwave && this.view) {
            this.shockwave.elapsed += step;
            this.emitReveal(this.view, this.shockwave);
        }
    }

    private draw(): void {
        const { context, view, atmosphere, renderer } = this;

        if (!view || !atmosphere || !renderer) {
            return;
        }

        context.globalCompositeOperation = 'source-over';
        context.drawImage(atmosphere.sky, 0, 0);
        atmosphere.starfield.draw(context, this.clock, clamp01(this.clock / STAR_FADE_IN));
        renderer.render(context, {
            story: this.story,
            clock: this.clock,
            yaw: this.yaw,
            pitch: this.pitch,
            charge: this.charge,
            starAge: this.story >= Timeline.star ? this.story - Timeline.star : null,
            shockwave: this.shockwave,
        });
        atmosphere.snowfall.draw(context, 1);

        if (this.quality.bloomEnabled) {
            this.bloomContext.drawImage(this.canvas, 0, 0, this.bloom.width, this.bloom.height);
        }
    }

    private get buildActivity(): number {
        const rising = clamp01((this.story - Timeline.needles.start) / 0.6);
        const settling = clamp01((this.story - Timeline.ornaments.end) / 1.2);

        return rising * (1 - settling);
    }

    private get pitch(): number {
        return lerp(START_PITCH, END_PITCH, easeInOutSine(this.story / Timeline.ornaments.end));
    }

    private get charge(): number {
        return this.shockwave ? 1 : clamp01(1 - (this.burstAt - this.story) / CHARGE_TIME);
    }

    private createShockwave(view: View, elapsed: number): Shockwave {
        const camera = createCamera(this.yaw, this.pitch);
        const star = project(view, camera, 0, Tree.starHeight, 0, { x: 0, y: 0, depth: 0 });
        const wave = new Shockwave(star.x, star.y, view.width, view.height);

        wave.elapsed = elapsed;

        return wave;
    }

    private emitReveal(view: View, wave: Shockwave): void {
        const ratio = view.pixelRatio;

        this.options.onReveal({
            x: wave.x / ratio,
            y: wave.y / ratio,
            radius: wave.holeRadius / ratio,
            feather: wave.feather / ratio,
        });
    }
}
