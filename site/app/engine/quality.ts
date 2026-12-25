const RESOLUTION_STEPS = [2, 1.5, 1.25, 1] as const;
const CONSTRAINED_MAX_RESOLUTION = 1.5;
const CONSTRAINED_CORES = 4;
const CONSTRAINED_MEMORY = 4;
const SLOW_FRAME_MS = 24;
const SAMPLE_FRAMES = 30;
const SETTLE_FRAMES = 20;
const MAX_TRUSTED_FRAME_MS = 250;

interface DeviceNavigator extends Navigator {
    deviceMemory?: number;
}

export function isConstrainedDevice(): boolean {
    const device = navigator as DeviceNavigator;

    return (
        window.matchMedia('(pointer: coarse)').matches ||
        (device.hardwareConcurrency ?? Infinity) <= CONSTRAINED_CORES ||
        (device.deviceMemory ?? Infinity) <= CONSTRAINED_MEMORY
    );
}

export class AdaptiveQuality {
    private level: number;
    private settle = SETTLE_FRAMES;
    private samples = 0;
    private total = 0;

    constructor(constrained: boolean) {
        const ceiling = constrained ? CONSTRAINED_MAX_RESOLUTION : RESOLUTION_STEPS[0];

        this.level = RESOLUTION_STEPS.findIndex((step) => step <= ceiling);
    }

    get resolution(): number {
        return RESOLUTION_STEPS[this.level];
    }

    get bloomEnabled(): boolean {
        return this.level < RESOLUTION_STEPS.length - 1;
    }

    record(frameMs: number): boolean {
        if (this.settle > 0) {
            this.settle -= 1;
            return false;
        }

        if (frameMs > MAX_TRUSTED_FRAME_MS) {
            return false;
        }

        this.total += frameMs;
        this.samples += 1;

        if (this.samples < SAMPLE_FRAMES) {
            return false;
        }

        const average = this.total / this.samples;

        this.total = 0;
        this.samples = 0;

        if (average <= SLOW_FRAME_MS || this.level >= RESOLUTION_STEPS.length - 1) {
            return false;
        }

        this.level += 1;
        this.settle = SETTLE_FRAMES;

        return true;
    }
}
