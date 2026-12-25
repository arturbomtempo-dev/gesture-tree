const SPEED = 0.95;
const LAG = 0.24;
const FEATHER = 0.14;
const FEATHER_GROWTH = 0.6;
const VELOCITY = 0.42;
const ACCELERATION = 0.9;

export class Shockwave {
    readonly life = 0.8;
    readonly speed: number;
    readonly lag: number;
    private readonly maxFeather: number;
    private readonly velocity: number;
    private readonly acceleration: number;
    private readonly reach: number;
    elapsed = 0;

    constructor(
        readonly x: number,
        readonly y: number,
        width: number,
        height: number
    ) {
        const span = Math.max(width, height);

        this.speed = span * SPEED;
        this.lag = span * LAG;
        this.maxFeather = span * FEATHER;
        this.velocity = span * VELOCITY;
        this.acceleration = span * ACCELERATION;
        this.reach = Math.max(
            Math.hypot(x, y),
            Math.hypot(width - x, y),
            Math.hypot(x, height - y),
            Math.hypot(width - x, height - y)
        );
    }

    get radius(): number {
        return this.elapsed * this.speed;
    }

    get holeRadius(): number {
        return Math.max(0, this.radius - this.lag);
    }

    get feather(): number {
        return Math.min(this.maxFeather, this.holeRadius * FEATHER_GROWTH);
    }

    get finished(): boolean {
        return this.holeRadius >= this.reach;
    }

    ageAt(distance: number): number {
        return (this.radius - distance) / this.speed;
    }

    offset(age: number): number {
        return this.velocity * age + this.acceleration * age * age;
    }
}
