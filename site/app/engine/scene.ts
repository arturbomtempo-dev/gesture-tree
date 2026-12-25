import { TAU, clamp01 } from './math';
import { createRandom, type Random } from './random';
import { Timeline } from './timeline';

export const Material = {
    Needle: 0,
    Trunk: 1,
    Snow: 2,
    Tinsel: 3,
    Light: 4,
    Ornament: 5,
    Ribbon: 6,
} as const;

export type Material = (typeof Material)[keyof typeof Material];

export type Vec3 = readonly [number, number, number];

export interface GroupTable {
    count: number;
    center: Float32Array;
    birth: Float32Array;
    material: Uint8Array;
    color: Float32Array;
    param: Float32Array;
}

export interface Scene {
    count: number;
    position: Float32Array;
    normal: Float32Array;
    color: Float32Array;
    material: Uint8Array;
    group: Uint16Array;
    birth: Float32Array;
    seed: Float32Array;
    binary: Uint8Array;
    groups: GroupTable;
}

const TIERS = 6;
const BASE_RADIUS = 0.43;
const FOLIAGE_BASE = 0.1;
const FOLIAGE_HEIGHT = 0.92;
const NO_MATERIAL = 255;

export const Tree = {
    foliageBase: FOLIAGE_BASE,
    foliageHeight: FOLIAGE_HEIGHT,
    groundRadius: 0.58,
    starHeight: FOLIAGE_BASE + FOLIAGE_HEIGHT + 0.045,
} as const;

const LIGHT_COLORS: readonly Vec3[] = [
    [1.0, 0.82, 0.52],
    [1.0, 0.24, 0.26],
    [0.3, 1.0, 0.45],
    [0.3, 0.58, 1.0],
    [1.0, 0.72, 0.18],
    [1.0, 0.38, 0.8],
    [0.35, 0.95, 1.0],
];

const ORNAMENT_COLORS: readonly Vec3[] = [
    [0.9, 0.08, 0.14],
    [1.0, 0.7, 0.16],
    [0.14, 0.38, 1.0],
    [0.82, 0.86, 0.96],
    [0.62, 0.22, 0.95],
    [0.95, 0.28, 0.55],
    [0.9, 0.08, 0.14],
];

const CAP_COLOR: Vec3 = [0.85, 0.75, 0.45];
const TINSEL_COLOR: Vec3 = [1.0, 0.76, 0.28];

export function silhouette(height: number): { radius: number; tier: number } {
    const h = clamp01(height);
    const tier = (h * TIERS) % 1;
    const taper = (1 - h) ** 0.9;

    return { radius: BASE_RADIUS * taper * (0.56 + 0.44 * (1 - tier) ** 1.3) + 0.004, tier };
}

function fibonacciSphere(count: number): Vec3[] {
    const golden = Math.PI * (1 + Math.sqrt(5));

    return Array.from({ length: count }, (_, index) => {
        const step = index + 0.5;
        const phi = Math.acos(1 - (2 * step) / count);
        const theta = golden * step;

        return [
            Math.cos(theta) * Math.sin(phi),
            Math.cos(phi),
            Math.sin(theta) * Math.sin(phi),
        ] as const;
    });
}

const scaled = (vector: Vec3, factor: number): Vec3 => [
    vector[0] * factor,
    vector[1] * factor,
    vector[2] * factor,
];

const distance = (a: Vec3, b: Vec3): number => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

const MIN_DENSITY = 0.35;
const ORNAMENT_POINTS = 260;
const MIN_ORNAMENT_POINTS = 60;

class SceneBuilder {
    private readonly random: Random;
    private readonly density: number;
    private readonly position: number[] = [];
    private readonly normal: number[] = [];
    private readonly color: number[] = [];
    private readonly material: number[] = [];
    private readonly group: number[] = [];
    private readonly birth: number[] = [];
    private readonly seed: number[] = [];
    private readonly binary: number[] = [];
    private readonly groupCenter: number[] = [0, 0, 0];
    private readonly groupBirth: number[] = [0];
    private readonly groupMaterial: number[] = [NO_MATERIAL];
    private readonly groupColor: number[] = [0, 0, 0];
    private readonly groupParam: number[] = [0];

    constructor(seed: number, density: number) {
        this.random = createRandom(seed);
        this.density = Math.min(1, Math.max(MIN_DENSITY, density));
    }

    private scaled(count: number): number {
        return Math.round(count * this.density);
    }

    snowbed(total = 9000): this {
        const { random } = this;
        const count = this.scaled(total);
        const limit = Tree.groundRadius;

        for (let index = 0; index < count; index++) {
            const radius = limit * Math.sqrt(random.next());
            const angle = random.next() * TAU;

            if (radius <= 0.05) {
                continue;
            }

            const bump = 0.006 * Math.sin(angle * 7 + radius * 31) + 0.004 * random.next();
            const tone = 0.72 + 0.28 * random.next();
            const edge = clamp01((radius - limit * 0.82) / (limit * 0.18));
            const shade = tone * (1 - 0.45 * edge);

            this.addPoint(
                [radius * Math.cos(angle), bump, radius * Math.sin(angle)],
                [0.25 * random.gaussian(), 1, 0.25 * random.gaussian()],
                [0.8 * shade, 0.87 * shade, shade],
                Material.Snow,
                Timeline.snowbed.at(radius / limit)
            );
        }

        return this;
    }

    trunk(total = 2400): this {
        const { random } = this;
        const count = this.scaled(total);
        const height = FOLIAGE_BASE + 0.06;

        for (let index = 0; index < count; index++) {
            const y = random.next() * height;
            const angle = random.next() * TAU;
            const radius = 0.055 + 0.02 * (1 - y / height) ** 3;
            const tone = 0.7 + 0.3 * random.next();

            this.addPoint(
                [radius * Math.cos(angle), y, radius * Math.sin(angle)],
                [Math.cos(angle), 0, Math.sin(angle)],
                [0.42 * tone, 0.25 * tone, 0.13 * tone],
                Material.Trunk,
                Timeline.trunk.at(y / height)
            );
        }

        return this;
    }

    needles(total = 30000): this {
        const { random } = this;
        const count = this.scaled(total);
        const heights: number[] = [];

        while (heights.length < count) {
            const height = random.next();

            if (random.next() < silhouette(height).radius / BASE_RADIUS) {
                heights.push(Math.min(height, 0.985));
            }
        }

        for (const height of heights) {
            const angle = random.next() * TAU;
            const { radius, tier } = silhouette(height);
            const inner = random.next() < 0.12;
            const wave =
                0.08 * Math.sin(angle * 11 + height * 41) * Math.cos(angle * 5 - height * 23);
            const bump =
                (1 + wave + random.range(-0.05, 0.05)) * (inner ? random.range(0.6, 0.9) : 1);
            const reach = radius * bump;
            const y = FOLIAGE_BASE + height * FOLIAGE_HEIGHT - 0.035 * (1 - tier) ** 4;
            const lift = 0.3 + 0.35 * (1 - tier);
            const tone = random.next();
            const occlusion = 1 - 0.55 * tier * tier - (inner ? 0.35 : 0);
            const snowy = tier < 0.06 && !inner && random.next() < 0.35;
            const frost = random.range(0.6, 0.85);
            const color: Vec3 = snowy
                ? [0.62 * frost, 0.74 * frost, 0.88 * frost]
                : [
                      (0.05 + 0.16 * tone) * occlusion,
                      (0.3 + 0.5 * tone) * occlusion,
                      (0.13 + 0.18 * tone) * occlusion,
                  ];

            this.addPoint(
                [reach * Math.cos(angle), y, reach * Math.sin(angle)],
                [
                    Math.cos(angle) + 0.28 * random.gaussian(),
                    lift + 0.28 * random.gaussian(),
                    Math.sin(angle) + 0.28 * random.gaussian(),
                ],
                color,
                Material.Needle,
                Timeline.needles.at(clamp01(height + random.range(-0.012, 0.012))),
                0,
                !snowy && random.next() < 0.3
            );
        }

        return this;
    }

    tinsel(total = 2600, turns = 3.2): this {
        const { random } = this;
        const count = this.scaled(total);
        const steps = Array.from({ length: count }, () => random.next()).sort((a, b) => a - b);

        for (const step of steps) {
            const height = 0.05 + 0.86 * step;
            const angle = step * turns * TAU + 0.8;
            const sag = 0.022 * Math.sin(Math.PI * ((step * turns * 5) % 1));
            const reach = silhouette(height).radius * 1.05 + 0.006 * random.gaussian();
            const y = FOLIAGE_BASE + height * FOLIAGE_HEIGHT - sag + 0.005 * random.gaussian();
            const tone = 0.75 + 0.25 * random.next();

            this.addPoint(
                [reach * Math.cos(angle), y, reach * Math.sin(angle)],
                [
                    Math.cos(angle) + 0.4 * random.gaussian(),
                    0.4 + 0.4 * random.gaussian(),
                    Math.sin(angle) + 0.4 * random.gaussian(),
                ],
                scaled(TINSEL_COLOR, tone),
                Material.Tinsel,
                Timeline.tinsel.at(step)
            );
        }

        return this;
    }

    lights(count = 150, turns = 5.5): this {
        const { random } = this;
        const bulb = fibonacciSphere(10);

        for (let index = 0; index < count; index++) {
            const step = (index + random.next() * 0.6) / count;
            const height = 0.03 + 0.92 * step;
            const angle = step * turns * TAU + random.gaussian() * 0.12;
            const reach = silhouette(height).radius * 1.04;
            const center: Vec3 = [
                reach * Math.cos(angle),
                FOLIAGE_BASE + height * FOLIAGE_HEIGHT,
                reach * Math.sin(angle),
            ];
            const color = random.pick(LIGHT_COLORS);
            const birth = Timeline.lights.at(step);
            const group = this.addGroup(center, birth, Material.Light, color, step);

            for (const direction of bulb) {
                this.addPoint(
                    scaled(direction, 0.012),
                    direction,
                    color,
                    Material.Light,
                    birth,
                    group
                );
            }
        }

        return this;
    }

    ornaments(count = 40, spacing = 0.1): this {
        const { random } = this;
        const spots: { center: Vec3; size: number }[] = [];

        for (let tries = 0; spots.length < count && tries < 6000; tries++) {
            const height = 0.04 + 0.84 * (1 - Math.sqrt(random.next()));
            const angle = random.next() * TAU;
            const size = random.range(0.028, 0.042) * (1 - 0.35 * height);
            const reach = silhouette(height).radius * 0.98 + size * 0.4;
            const center: Vec3 = [
                reach * Math.cos(angle),
                FOLIAGE_BASE + height * FOLIAGE_HEIGHT - size * 0.6,
                reach * Math.sin(angle),
            ];

            if (spots.every((spot) => distance(spot.center, center) > spacing)) {
                spots.push({ center, size });
            }
        }

        spots.sort((a, b) => a.center[1] - b.center[1]);

        const cap = fibonacciSphere(14);
        const last = Math.max(1, spots.length - 1);

        spots.forEach(({ center, size }, index) => {
            const color = random.pick(ORNAMENT_COLORS);
            const birth = Timeline.ornaments.at((0.86 * index) / last);
            const group = this.addGroup(center, birth, Material.Ornament, color);

            const points = Math.max(
                MIN_ORNAMENT_POINTS,
                Math.floor(this.scaled(ORNAMENT_POINTS) * (size / 0.035) ** 2)
            );

            for (const direction of fibonacciSphere(points)) {
                this.addPoint(
                    scaled(direction, size),
                    direction,
                    color,
                    Material.Ornament,
                    birth,
                    group
                );
            }

            for (const direction of cap) {
                const bead = scaled(direction, size * 0.22);

                this.addPoint(
                    [bead[0], size * 1.05 + bead[1], bead[2]],
                    direction,
                    CAP_COLOR,
                    Material.Ribbon,
                    birth,
                    group
                );
            }
        });

        return this;
    }

    build(): Scene {
        const count = this.birth.length;
        const order = sortByBirth(this.birth);
        const position = new Float32Array(count * 3);
        const normal = new Float32Array(count * 3);
        const color = new Float32Array(count * 3);
        const material = new Uint8Array(count);
        const group = new Uint16Array(count);
        const birth = new Float32Array(count);
        const seed = new Float32Array(count);
        const binary = new Uint8Array(count);

        for (let target = 0; target < count; target++) {
            const source = order[target];

            for (let axis = 0; axis < 3; axis++) {
                position[target * 3 + axis] = this.position[source * 3 + axis];
                normal[target * 3 + axis] = this.normal[source * 3 + axis];
                color[target * 3 + axis] = this.color[source * 3 + axis];
            }

            material[target] = this.material[source];
            group[target] = this.group[source];
            birth[target] = this.birth[source];
            seed[target] = this.seed[source];
            binary[target] = this.binary[source];
        }

        return {
            count,
            position,
            normal,
            color,
            material,
            group,
            birth,
            seed,
            binary,
            groups: {
                count: this.groupBirth.length,
                center: Float32Array.from(this.groupCenter),
                birth: Float32Array.from(this.groupBirth),
                material: Uint8Array.from(this.groupMaterial),
                color: Float32Array.from(this.groupColor),
                param: Float32Array.from(this.groupParam),
            },
        };
    }

    private addGroup(
        center: Vec3,
        birth: number,
        material: Material,
        color: Vec3,
        param = 0
    ): number {
        this.groupCenter.push(center[0], center[1], center[2]);
        this.groupBirth.push(birth);
        this.groupMaterial.push(material);
        this.groupColor.push(color[0], color[1], color[2]);
        this.groupParam.push(param);

        return this.groupBirth.length - 1;
    }

    private addPoint(
        position: Vec3,
        normal: Vec3,
        color: Vec3,
        material: Material,
        birth: number,
        group = 0,
        binary = false
    ): void {
        const length = Math.max(1e-9, Math.hypot(normal[0], normal[1], normal[2]));

        this.position.push(position[0], position[1], position[2]);
        this.normal.push(normal[0] / length, normal[1] / length, normal[2] / length);
        this.color.push(color[0], color[1], color[2]);
        this.material.push(material);
        this.group.push(group);
        this.birth.push(birth);
        this.seed.push(this.random.next());
        this.binary.push(binary ? 1 : 0);
    }
}

const BIRTH_PRECISION = 100000;
const INDEX_RANGE = 2 ** 20;

function sortByBirth(births: readonly number[]): Uint32Array {
    const keys = new Float64Array(births.length);

    for (let index = 0; index < births.length; index++) {
        keys[index] = Math.round(births[index] * BIRTH_PRECISION) * INDEX_RANGE + index;
    }

    keys.sort();

    const order = new Uint32Array(births.length);

    for (let index = 0; index < keys.length; index++) {
        order[index] = keys[index] % INDEX_RANGE;
    }

    return order;
}

export function buildScene(density = 1, seed = 2026): Scene {
    return new SceneBuilder(seed, density)
        .snowbed()
        .trunk()
        .needles()
        .tinsel()
        .lights()
        .ornaments()
        .build();
}
