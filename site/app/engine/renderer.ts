import { BITS, Glyph, GlyphAtlas, Ramps, colorKey, pickGlyph } from './glyphs';
import { GlowSprites } from './glow';
import { TAU, clamp01, easeOutBack, fract, lerp } from './math';
import { Material, Tree, silhouette, type Scene } from './scene';
import type { Shockwave } from './shockwave';
import { Timeline } from './timeline';
import { createCamera, project, type Camera, type Projection, type View } from './view';

export interface FrameState {
    story: number;
    clock: number;
    yaw: number;
    pitch: number;
    charge: number;
    starAge: number | null;
    shockwave: Shockwave | null;
}

type Color = readonly [number, number, number];

function unit(x: number, y: number, z: number): Color {
    const length = Math.hypot(x, y, z);

    return [x / length, y / length, z / length];
}

const LIGHT_DIRECTION = unit(-0.45, 0.62, -0.64);
const HALF_VECTOR = unit(LIGHT_DIRECTION[0], LIGHT_DIRECTION[1], LIGHT_DIRECTION[2] - 1);
const FLASH: Color = [0.65, 1, 0.85];
const SEED_COLOR: Color = [1, 0.86, 0.55];
const RIPPLE_COLOR: Color = [0.55, 0.95, 0.85];
const GOLD: Color = [1, 0.78, 0.25];
const STAR_GLOW: Color = [0.7, 0.55, 0.25];
const BUILD_GLOW: Color = [0.25, 0.75, 0.6];

const SHOCK_RINGS: readonly { offset: number; weight: number; color: Color }[] = [
    { offset: 0, weight: 1, color: [1, 0.86, 0.55] },
    { offset: 1.3, weight: 0.6, color: [0.75, 0.95, 0.85] },
    { offset: 2.6, weight: 0.3, color: RIPPLE_COLOR },
];

const SEED_HEIGHT = 1.05;
const SPLASH_TIME = 1.4;
const SPRAY_COUNT = 14;
const TRAIL_LENGTH = 15;
const FRESH_TIME = 0.45;
const GLITCH_TIME = 0.2;
const BACKFACE_LIMIT = 0.35;
const DISSOLVE_RATE = 2.2;

function upperBound(values: Float32Array, target: number): number {
    let low = 0;
    let high = values.length;

    while (low < high) {
        const middle = (low + high) >>> 1;

        if (values[middle] <= target) {
            low = middle + 1;
        } else {
            high = middle;
        }
    }

    return low;
}

export class TreeRenderer {
    private view: View | null = null;
    private atlas: GlyphAtlas | null = null;
    private readonly glow = new GlowSprites();
    private readonly projection: Projection = { x: 0, y: 0, depth: 0 };
    private readonly hitAge: Float32Array;
    private readonly groupScale: Float32Array;
    private readonly groupBright: Float32Array;
    private readonly groupSeed: Float32Array;
    private readonly groupSeen: Uint32Array;
    private depth = new Float32Array(0);
    private owner = new Int32Array(0);
    private touched = new Int32Array(0);
    private touchedCount = 0;
    private frameId = 0;
    private red = 0;
    private green = 0;
    private blue = 0;

    constructor(
        private readonly scene: Scene,
        private readonly fontFamily: string
    ) {
        const groups = scene.groups.count;

        this.hitAge = new Float32Array(scene.count);
        this.groupScale = new Float32Array(groups);
        this.groupBright = new Float32Array(groups);
        this.groupSeen = new Uint32Array(groups);
        this.groupSeed = Float32Array.from({ length: groups }, (_, group) =>
            fract(Math.sin(group * 12.9898) * 43758.5453)
        );
    }

    resize(view: View): void {
        const previous = this.view;

        if (
            !previous ||
            previous.cellWidth !== view.cellWidth ||
            previous.cellHeight !== view.cellHeight
        ) {
            this.atlas = new GlyphAtlas(view.cellWidth, view.cellHeight, this.fontFamily);
        }

        const cells = view.columns * view.rows;

        this.depth = new Float32Array(cells);
        this.owner = new Int32Array(cells).fill(-1);
        this.touched = new Int32Array(cells);
        this.touchedCount = 0;
        this.view = view;
    }

    render(context: CanvasRenderingContext2D, frame: FrameState): void {
        const { view, atlas } = this;

        if (!view || !atlas) {
            return;
        }

        const camera = createCamera(frame.yaw, frame.pitch);

        this.frameId += 1;
        this.updateGroups(frame);
        this.drawSeed(context, view, atlas, frame, camera);
        this.rasterize(view, frame, camera);
        this.drawCells(context, view, atlas, frame, camera);
        this.drawGlows(context, view, frame, camera);

        if (frame.shockwave) {
            this.drawShockwave(context, view, atlas, frame, frame.shockwave);
        } else if (frame.starAge !== null) {
            this.drawStar(context, view, atlas, frame, camera, frame.starAge);
        }

        context.globalCompositeOperation = 'source-over';
    }

    prime(frame: FrameState, budget: number): void {
        const { view, atlas } = this;

        if (!view || !atlas) {
            return;
        }

        const camera = createCamera(frame.yaw, frame.pitch);

        let remaining = budget;

        this.updateGroups(frame);
        this.rasterize(view, frame, camera);

        for (let position = 0; position < this.touchedCount; position++) {
            const cell = this.touched[position];
            const index = this.owner[cell];

            this.owner[cell] = -1;

            if (remaining <= 0) {
                continue;
            }

            const glyph = this.shade(index, frame, camera);
            const visible = glyph !== Glyph.Space && this.red + this.green + this.blue >= 0.03;

            if (visible && atlas.prime(colorKey(glyph, this.red, this.green, this.blue))) {
                remaining -= 1;
            }
        }

        this.touchedCount = 0;
    }

    private updateGroups(frame: FrameState): void {
        const { groups } = this.scene;
        const { story, clock } = frame;

        this.groupScale[0] = 1;

        for (let group = 1; group < groups.count; group++) {
            const age = story - groups.birth[group];
            const material = groups.material[group];
            const isLight = material === Material.Light;
            const pops = isLight || material === Material.Ornament;
            const chase = fract(groups.param[group] * 7 - clock * 0.8) < 0.1;
            const twinkle = 0.58 + 0.42 * Math.sin(clock * 2.4 + this.groupSeed[group] * TAU);

            this.groupScale[group] = pops
                ? Math.max(0, easeOutBack(age / (isLight ? 0.25 : 0.45)))
                : 1;
            this.groupBright[group] = age < 0.35 ? 1.6 : chase ? 1.25 : twinkle;
        }
    }

    private rasterize(view: View, frame: FrameState, camera: Camera): void {
        const { scene, groupScale, hitAge, depth, owner, touched } = this;
        const { position, normal, material, group, seed } = scene;
        const center = scene.groups.center;
        const { cosYaw, sinYaw, cosPitch, sinPitch } = camera;
        const { pivot, distance, scale, centerX, centerY, cellWidth, cellHeight, columns, rows } =
            view;
        const wave = frame.shockwave;
        const alive = upperBound(scene.birth, frame.story);
        let count = this.touchedCount;

        for (let index = 0; index < alive; index++) {
            const owned = group[index];
            const size = groupScale[owned];

            if (size <= 0) {
                continue;
            }

            const offset = index * 3;
            const normalX = normal[offset];
            const normalY = normal[offset + 1];
            const normalZ = normal[offset + 2];
            const facing = (-normalX * sinYaw + normalZ * cosYaw) * cosPitch - normalY * sinPitch;

            if (facing >= BACKFACE_LIMIT && material[index] !== Material.Light) {
                continue;
            }

            const x = center[owned * 3] + position[offset] * size;
            const y = center[owned * 3 + 1] + position[offset + 1] * size;
            const z = center[owned * 3 + 2] + position[offset + 2] * size;
            const rotatedX = x * cosYaw + z * sinYaw;
            const rotatedZ = -x * sinYaw + z * cosYaw;
            const lifted = y - pivot;
            const screenY = lifted * cosPitch + rotatedZ * sinPitch;
            const pointDepth = rotatedZ * cosPitch - lifted * sinPitch;
            const perspective = (distance / (distance + pointDepth)) * scale;
            let sx = centerX + rotatedX * perspective;
            let sy = centerY - screenY * perspective;
            let age = -1;

            if (wave) {
                const dx = sx - wave.x;
                const dy = sy - wave.y;
                const reach = Math.hypot(dx, dy) || 1;

                age = wave.ageAt(reach);

                if (age >= wave.life) {
                    continue;
                }

                if (age > 0) {
                    const push = (wave.offset(age) * (0.45 + seed[index])) / reach;

                    sx += dx * push;
                    sy += dy * push;
                }
            }

            const column = Math.floor(sx / cellWidth);
            const row = Math.floor(sy / cellHeight);

            if (column < 0 || column >= columns || row < 0 || row >= rows) {
                continue;
            }

            const cell = row * columns + column;

            hitAge[index] = age;

            if (owner[cell] < 0) {
                touched[count++] = cell;
                owner[cell] = index;
                depth[cell] = pointDepth;
            } else if (pointDepth < depth[cell]) {
                owner[cell] = index;
                depth[cell] = pointDepth;
            }
        }

        this.touchedCount = count;
    }

    private drawCells(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        frame: FrameState,
        camera: Camera
    ): void {
        const { columns, cellWidth, cellHeight } = view;
        const { group } = this.scene;

        context.globalCompositeOperation = 'source-over';

        for (let position = 0; position < this.touchedCount; position++) {
            const cell = this.touched[position];
            const index = this.owner[cell];

            this.owner[cell] = -1;
            this.groupSeen[group[index]] = this.frameId;

            if (this.isDissolved(cell, index, frame.shockwave)) {
                continue;
            }

            const glyph = this.shade(index, frame, camera);

            if (glyph === Glyph.Space || this.red + this.green + this.blue < 0.03) {
                continue;
            }

            atlas.queue(
                colorKey(glyph, this.red, this.green, this.blue),
                (cell % columns) * cellWidth,
                Math.floor(cell / columns) * cellHeight
            );
        }

        this.touchedCount = 0;
        atlas.flush(context);
    }

    private isDissolved(cell: number, index: number, wave: Shockwave | null): boolean {
        const hit = this.hitAge[index];

        if (!wave || hit <= 0) {
            return false;
        }

        return fract(Math.sin(cell * 12.9898) * 43758.5453) < (hit / wave.life) * DISSOLVE_RATE;
    }

    private shade(index: number, frame: FrameState, camera: Camera): number {
        const { scene } = this;
        const offset = index * 3;
        const normalX = scene.normal[offset];
        const normalY = scene.normal[offset + 1];
        const normalZ = scene.normal[offset + 2];
        const x = normalX * camera.cosYaw + normalZ * camera.sinYaw;
        const z = -normalX * camera.sinYaw + normalZ * camera.cosYaw;
        const y = normalY * camera.cosPitch + z * camera.sinPitch;
        const depth = z * camera.cosPitch - normalY * camera.sinPitch;
        const diffuse = clamp01(
            x * LIGHT_DIRECTION[0] + y * LIGHT_DIRECTION[1] + depth * LIGHT_DIRECTION[2]
        );
        const specular =
            clamp01(x * HALF_VECTOR[0] + y * HALF_VECTOR[1] + depth * HALF_VECTOR[2]) ** 28;
        const seed = scene.seed[index];
        const red = scene.color[offset];
        const green = scene.color[offset + 1];
        const blue = scene.color[offset + 2];
        const material = scene.material[index];
        const { clock, story, charge } = frame;
        let glyph: number;

        switch (material) {
            case Material.Needle: {
                const level = (0.28 + 0.84 * diffuse) * (0.8 + 0.3 * seed);
                const sparkle = fract(seed * 97 + clock * 0.15) > 0.996 ? 0.5 : 0;
                const tone = level * 1.35;

                this.setColor(red * tone + sparkle, green * tone + sparkle, blue * tone + sparkle);
                glyph = scene.binary[index]
                    ? BITS[Math.floor(clock * (0.3 + seed * 1.2) + seed * 9) & 1]
                    : pickGlyph(Ramps.needle, level);
                break;
            }

            case Material.Trunk:
            case Material.Ribbon: {
                const isRibbon = material === Material.Ribbon;
                const level = 0.25 + 0.75 * diffuse;
                const shine = specular * (isRibbon ? 0.35 : 0.1);
                const tone = level * 1.2;

                this.setColor(red * tone + shine, green * tone + shine, blue * tone + shine);
                glyph = pickGlyph(isRibbon ? Ramps.ribbon : Ramps.trunk, level);
                break;
            }

            case Material.Snow: {
                const level = (0.55 + 0.45 * diffuse) * (0.8 + 0.2 * seed);
                const sparkles = fract(seed * 131 + clock * 0.35) > 0.985;
                const sparkle = sparkles ? 0.6 : 0;

                this.setColor(
                    red * level + sparkle,
                    green * level + sparkle,
                    blue * level + sparkle
                );
                glyph = sparkles ? Glyph.Star : pickGlyph(Ramps.snow, level * seed + 0.2);
                break;
            }

            case Material.Tinsel: {
                const shimmer = 0.75 + 0.35 * Math.sin(clock * 5 + seed * 40);
                const tone = (0.35 + 0.9 * diffuse) * shimmer;
                const shine = specular * 0.6;

                this.setColor(red * tone + shine, green * tone + shine, blue * tone + shine);
                glyph = Glyph.Tilde;
                break;
            }

            case Material.Ornament: {
                const level = 0.12 + 0.88 * diffuse;
                const shine = specular * 0.95;
                const tone = level * 1.15;

                this.setColor(red * tone + shine, green * tone + shine, blue * tone + shine);
                glyph = specular > 0.45 ? Glyph.At : pickGlyph(Ramps.ornament, level);
                break;
            }

            default: {
                const bright = this.groupBright[scene.group[index]];
                const boost = bright > 1 ? 0.35 : 0;
                const tone = 0.35 + bright;

                this.setColor(red * tone + boost, green * tone + boost, blue * tone + boost);
                glyph = bright > 0.8 ? Glyph.At : Glyph.SmallO;
            }
        }

        const age = story - scene.birth[index];

        if (age < FRESH_TIME && material !== Material.Light && material !== Material.Snow) {
            const flash = 1 - age / FRESH_TIME;
            const keep = 1 - flash;

            this.setColor(
                this.red * keep + FLASH[0] * flash * 1.1,
                this.green * keep + FLASH[1] * flash * 1.1,
                this.blue * keep + FLASH[2] * flash * 1.1
            );

            if (age < GLITCH_TIME) {
                glyph = BITS[Math.floor(clock * 30 + seed * 10) & 1];
            }
        }

        if (charge > 0) {
            const warmth = 0.22 * charge * charge;

            this.setColor(
                this.red + GOLD[0] * warmth,
                this.green + GOLD[1] * warmth,
                this.blue + GOLD[2] * warmth
            );
        }

        const wave = frame.shockwave;
        const hit = this.hitAge[index];

        if (wave && hit > 0) {
            const fade = (1 - hit / wave.life) ** 1.6;
            const heat = Math.min(1, hit * 5);

            this.setColor(
                lerp(this.red, GOLD[0] * 1.2, heat) * fade,
                lerp(this.green, GOLD[1] * 1.2, heat) * fade,
                lerp(this.blue, GOLD[2] * 1.2, heat) * fade
            );
            glyph = BITS[Math.floor(clock * 28 + seed * 13) & 1];
        }

        return glyph;
    }

    private drawGlows(
        context: CanvasRenderingContext2D,
        view: View,
        frame: FrameState,
        camera: Camera
    ): void {
        const { groups } = this.scene;
        const { projection: point } = this;
        const wave = frame.shockwave;

        context.globalCompositeOperation = 'lighter';

        for (let group = 1; group < groups.count; group++) {
            const material = groups.material[group];

            if (this.groupSeen[group] !== this.frameId) {
                continue;
            }

            if (material !== Material.Light && material !== Material.Ornament) {
                continue;
            }

            project(
                view,
                camera,
                groups.center[group * 3],
                groups.center[group * 3 + 1],
                groups.center[group * 3 + 2],
                point
            );

            let { x, y } = point;
            let fade = 1;

            if (wave) {
                const dx = x - wave.x;
                const dy = y - wave.y;
                const reach = Math.hypot(dx, dy) || 1;
                const age = wave.ageAt(reach);

                if (age >= wave.life) {
                    continue;
                }

                if (age > 0) {
                    const push = wave.offset(age) / reach;

                    fade = 1 - age / wave.life;
                    x += dx * push;
                    y += dy * push;
                }
            }

            const red = groups.color[group * 3];
            const green = groups.color[group * 3 + 1];
            const blue = groups.color[group * 3 + 2];

            if (material === Material.Light) {
                const bright = this.groupBright[group] * this.groupScale[group] * fade;
                const radius = view.cellWidth * (2.6 + 1.2 * bright);
                const tone = 0.55 * bright;

                this.glow.draw(
                    context,
                    x,
                    y,
                    radius,
                    radius,
                    red * tone,
                    green * tone,
                    blue * tone
                );
            } else {
                const radius = view.scale * 0.075;
                const tone = 0.22 * fade;

                this.glow.draw(
                    context,
                    x,
                    y,
                    radius,
                    radius,
                    red * tone,
                    green * tone,
                    blue * tone
                );
            }
        }

        const progress = Timeline.needles.progress(frame.story);

        if (!wave && progress > 0 && progress < 1) {
            const height = Tree.foliageBase + progress * Tree.foliageHeight;
            const radius = silhouette(progress).radius * view.scale * 1.6 + view.cellWidth * 4;

            project(view, camera, 0, height, 0, point);
            this.glow.draw(context, point.x, point.y, radius, radius * 0.22, ...BUILD_GLOW);
        }
    }

    private drawStar(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        frame: FrameState,
        camera: Camera,
        age: number
    ): void {
        const { clock, charge } = frame;
        const point = project(view, camera, 0, Tree.starHeight, 0, this.projection);
        const originX = point.x;
        const originY = point.y;
        const grow = easeOutBack(age / 0.9);
        const pulse = 1 + 0.06 * Math.sin(clock * 3) + 0.07 * charge * Math.sin(clock * 24);
        const radius = view.scale * 0.085 * grow * pulse * (1 + 0.6 * charge * charge);
        const flash = Math.max(0, 1 - age / 1.2) ** 2 + 0.8 * charge * charge;

        context.globalCompositeOperation = 'lighter';
        this.glow.draw(
            context,
            originX,
            originY,
            radius * 4.5,
            radius * 4.5,
            0.55 + flash,
            0.4 + flash,
            0.12 + flash
        );
        this.glow.draw(context, originX, originY, radius * 1.8, radius * 1.8, ...STAR_GLOW);

        const rays = 1 + 3 * charge;

        context.strokeStyle = `rgb(${Math.round(60 * rays)} ${Math.round(48 * rays)} ${Math.round(20 * rays)})`;
        context.lineWidth = view.pixelRatio;
        context.beginPath();

        for (let ray = 0; ray < 4; ray++) {
            const angle = clock * (0.25 + 1.5 * charge) + (ray * Math.PI) / 4;
            const length = radius * (ray % 2 === 0 ? 3.2 : 2.2) * (1 + charge);
            const dx = Math.cos(angle) * length;
            const dy = Math.sin(angle) * length;

            context.moveTo(originX - dx, originY - dy);
            context.lineTo(originX + dx, originY + dy);
        }

        context.stroke();

        if (radius < 1) {
            return;
        }

        const { cellWidth, cellHeight } = view;
        const squash = lerp(Math.max(0.35, Math.abs(Math.cos(clock * 0.7))), 1, charge);
        const firstColumn = Math.max(0, Math.floor((originX - radius) / cellWidth));
        const lastColumn = Math.floor((originX + radius) / cellWidth) + 1;
        const firstRow = Math.max(0, Math.floor((originY - radius) / cellHeight));
        const lastRow = Math.floor((originY + radius) / cellHeight) + 1;

        context.globalCompositeOperation = 'source-over';

        for (let row = firstRow; row <= lastRow; row++) {
            for (let column = firstColumn; column <= lastColumn; column++) {
                const px = ((column + 0.5) * cellWidth - originX) / squash;
                const py = (row + 0.5) * cellHeight - originY;
                const reach = Math.hypot(px, py);
                const spike = fract((Math.atan2(px, -py) / TAU) * 5 + 1);
                const edge = radius * 0.42 + radius * 0.58 * Math.abs(1 - 2 * spike) ** 2.2;

                if (reach >= edge) {
                    continue;
                }

                const relative = reach / edge;
                const glyph =
                    relative < 0.3
                        ? Glyph.At
                        : relative < 0.6
                          ? Glyph.Hash
                          : relative < 0.85
                            ? Glyph.Star
                            : Glyph.Plus;
                const tone = 1.25 - 0.5 * relative;
                const light = 0.6 * (1 - relative) + flash;

                atlas.queue(
                    colorKey(
                        glyph,
                        GOLD[0] * tone + light,
                        GOLD[1] * tone + light,
                        GOLD[2] * tone + light
                    ),
                    column * cellWidth,
                    row * cellHeight
                );
            }
        }

        atlas.flush(context);
    }

    private drawShockwave(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        frame: FrameState,
        wave: Shockwave
    ): void {
        const { elapsed } = wave;
        const burst = Math.max(0, 1 - elapsed / 0.7) ** 2;

        context.globalCompositeOperation = 'lighter';

        if (burst > 0) {
            const halo = view.scale * (0.3 + 2.6 * elapsed);
            const core = view.scale * 0.12 * (1 + 3 * elapsed);

            this.glow.draw(
                context,
                wave.x,
                wave.y,
                halo,
                halo,
                1.4 * burst,
                1.2 * burst,
                0.8 * burst
            );
            this.glow.draw(context, wave.x, wave.y, core, core, 2 * burst, 2 * burst, 2 * burst);
        }

        const strength = Math.max(0, 1 - elapsed / 1.5);

        if (strength <= 0) {
            return;
        }

        const { cellWidth, cellHeight, width, height } = view;

        context.globalCompositeOperation = 'source-over';

        SHOCK_RINGS.forEach((ring, ringIndex) => {
            const radius = wave.radius - ring.offset * cellHeight;

            if (radius <= 0) {
                return;
            }

            const count = Math.ceil((TAU * radius) / (cellWidth * 1.2));
            const intensity = strength * ring.weight * 1.2;
            const [red, green, blue] = ring.color;

            for (let step = 0; step < count; step++) {
                const angle = (step / count) * TAU;
                const x = wave.x + Math.cos(angle) * radius;
                const y = wave.y + Math.sin(angle) * radius;

                if (x < 0 || y < 0 || x >= width || y >= height) {
                    continue;
                }

                const glyph = BITS[Math.floor(frame.clock * 26 + step * 1.7 + ringIndex * 5) & 1];

                atlas.queue(
                    colorKey(glyph, red * intensity, green * intensity, blue * intensity),
                    Math.floor(x / cellWidth) * cellWidth,
                    Math.floor(y / cellHeight) * cellHeight
                );
            }
        });

        atlas.flush(context);
    }

    private drawSeed(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        frame: FrameState,
        camera: Camera
    ): void {
        const time = frame.story;
        const end = Timeline.seed.end;

        if (time <= 0 || time > end + SPLASH_TIME || frame.shockwave) {
            return;
        }

        if (time <= end) {
            this.drawFall(context, view, atlas, frame, camera, time / end);
        } else {
            this.drawSplash(context, view, atlas, frame, camera, time - end);
        }
    }

    private drawFall(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        frame: FrameState,
        camera: Camera,
        progress: number
    ): void {
        const point = this.projection;

        context.globalCompositeOperation = 'source-over';

        for (let step = 1; step <= TRAIL_LENGTH; step++) {
            const trail = Math.max(0, progress - step * 0.035);
            const fade = 1 - ((step - 1) / (TRAIL_LENGTH - 1)) * 0.85;
            const glyph = BITS[Math.floor(frame.clock * 24 + step * 3.7) & 1];

            project(view, camera, 0, SEED_HEIGHT * (1 - trail * trail), 0, point);
            this.drawPoint(context, view, atlas, point, glyph, RIPPLE_COLOR, fade);
        }

        project(view, camera, 0, SEED_HEIGHT * (1 - progress * progress), 0, point);

        const originX = point.x;
        const originY = point.y;
        const stretch = 1 + 1.6 * progress;
        const radius = view.scale * 0.03;
        const top = radius * 2.4 * stretch;

        context.globalCompositeOperation = 'lighter';
        this.glow.draw(
            context,
            originX,
            originY,
            radius * 5,
            radius * 5 * stretch,
            SEED_COLOR[0] * 0.7,
            SEED_COLOR[1] * 0.7,
            SEED_COLOR[2] * 0.7
        );
        this.glow.draw(context, originX, originY, radius * 1.6, radius * 1.6 * stretch, 1, 1, 1);
        context.globalCompositeOperation = 'source-over';

        const { cellWidth, cellHeight } = view;
        const firstColumn = Math.floor((originX - radius) / cellWidth);
        const lastColumn = Math.floor((originX + radius) / cellWidth) + 1;
        const firstRow = Math.max(0, Math.floor((originY - top) / cellHeight));
        const lastRow = Math.floor((originY + radius) / cellHeight) + 1;

        for (let row = firstRow; row <= lastRow; row++) {
            for (let column = firstColumn; column <= lastColumn; column++) {
                const px = (column + 0.5) * cellWidth - originX;
                const py = (row + 0.5) * cellHeight - originY;

                if (py > radius || py < -top) {
                    continue;
                }

                const width =
                    py > 0
                        ? radius * Math.sqrt(clamp01(1 - (py / radius) ** 2))
                        : radius * (1 + py / top);

                if (Math.abs(px) > Math.max(width, cellWidth * 0.5)) {
                    continue;
                }

                const relative = Math.hypot(px, Math.max(py, 0)) / radius;
                const glyph =
                    relative < 0.45 ? Glyph.At : relative < 0.8 ? Glyph.BigO : Glyph.SmallO;
                const tone = 1.3 - 0.4 * relative;

                atlas.queue(
                    colorKey(
                        glyph,
                        SEED_COLOR[0] * tone + 0.25,
                        SEED_COLOR[1] * tone + 0.25,
                        SEED_COLOR[2] * tone + 0.25
                    ),
                    column * cellWidth,
                    row * cellHeight
                );
            }
        }

        atlas.flush(context);
    }

    private drawSplash(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        frame: FrameState,
        camera: Camera,
        age: number
    ): void {
        const point = project(view, camera, 0, 0, 0, this.projection);
        const flash = Math.max(0, 1 - age / 0.45) ** 2;

        if (flash > 0) {
            const radius = view.scale * (0.12 + 0.25 * age);

            context.globalCompositeOperation = 'lighter';
            this.glow.draw(
                context,
                point.x,
                point.y,
                radius * 2.2,
                radius * 0.7,
                SEED_COLOR[0] * flash,
                SEED_COLOR[1] * flash,
                SEED_COLOR[2] * flash
            );
        }

        context.globalCompositeOperation = 'source-over';

        const snow = Timeline.snowbed.progress(Timeline.seed.end + age);

        this.drawRing(
            context,
            view,
            atlas,
            camera,
            frame.clock,
            Tree.groundRadius * 1.04 * snow,
            (1 - snow) ** 0.6,
            Glyph.SmallO
        );
        this.drawRing(
            context,
            view,
            atlas,
            camera,
            frame.clock,
            Tree.groundRadius * 1.25 * easeOutBack(age / 0.7, 1.2),
            Math.max(0, 1 - age / 0.8),
            Glyph.Star
        );

        if (age >= 0.6) {
            return;
        }

        const fade = (1 - age / 0.6) * 1.2;

        for (let drop = 0; drop < SPRAY_COUNT; drop++) {
            const angle = (drop / SPRAY_COUNT) * TAU + Math.sin(drop * 12.9898) * 0.4;
            const reach = ((0.1 + 0.08 * fract(drop * 0.618)) * age) / 0.6;
            const lift = (0.9 + 0.5 * fract(drop * 0.414)) * age - 4 * age * age;

            project(
                view,
                camera,
                reach * Math.cos(angle),
                Math.max(lift, 0),
                reach * Math.sin(angle),
                point
            );
            this.drawPoint(
                context,
                view,
                atlas,
                point,
                lift > 0.03 ? Glyph.Colon : Glyph.Dot,
                SEED_COLOR,
                fade
            );
        }
    }

    private drawRing(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        camera: Camera,
        clock: number,
        radius: number,
        strength: number,
        glyph: number
    ): void {
        if (radius <= 0.01 || strength <= 0.02) {
            return;
        }

        const count = Math.max(24, Math.floor(radius * 220));
        const point = this.projection;

        for (let step = 0; step < count; step++) {
            const angle = (step / count) * TAU + clock * 0.4;

            project(view, camera, radius * Math.cos(angle), 0.012, radius * Math.sin(angle), point);
            this.drawPoint(context, view, atlas, point, glyph, RIPPLE_COLOR, strength * 1.2);
        }
    }

    private drawPoint(
        context: CanvasRenderingContext2D,
        view: View,
        atlas: GlyphAtlas,
        point: Projection,
        glyph: number,
        color: Color,
        intensity: number
    ): void {
        const column = Math.floor(point.x / view.cellWidth);
        const row = Math.floor(point.y / view.cellHeight);

        if (column < 0 || column >= view.columns || row < 0 || row >= view.rows) {
            return;
        }

        atlas.draw(
            context,
            colorKey(glyph, color[0] * intensity, color[1] * intensity, color[2] * intensity),
            column * view.cellWidth,
            row * view.cellHeight
        );
    }

    private setColor(red: number, green: number, blue: number): void {
        this.red = red;
        this.green = green;
        this.blue = blue;
    }
}
