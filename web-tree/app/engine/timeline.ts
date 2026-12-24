import { clamp01 } from './math';

export class Span {
    constructor(
        readonly start: number,
        readonly end: number
    ) {}

    get duration(): number {
        return this.end - this.start;
    }

    progress(time: number): number {
        return clamp01((time - this.start) / this.duration);
    }

    at(amount: number): number {
        return this.start + this.duration * amount;
    }
}

export const Timeline = {
    seed: new Span(0, 0.5),
    snowbed: new Span(0.5, 1.3),
    trunk: new Span(1.0, 1.6),
    needles: new Span(1.4, 4.4),
    tinsel: new Span(4.0, 5.0),
    lights: new Span(4.4, 5.6),
    ornaments: new Span(4.9, 6.3),
    star: 6.4,
    burst: 7.7,
} as const;
