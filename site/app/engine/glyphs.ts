import { createCanvas, getContext2d } from './canvas';
import { clamp } from './math';

export const GLYPHS = ' .:-=+*#%@01oO~|!';

const indexOf = (char: string): number => GLYPHS.indexOf(char);

const ramp = (chars: string): Uint8Array => Uint8Array.from(chars, (char) => indexOf(char));

export const Glyph = {
    Space: indexOf(' '),
    Dot: indexOf('.'),
    Colon: indexOf(':'),
    Plus: indexOf('+'),
    Star: indexOf('*'),
    Hash: indexOf('#'),
    At: indexOf('@'),
    SmallO: indexOf('o'),
    BigO: indexOf('O'),
    Tilde: indexOf('~'),
} as const;

export const Ramps = {
    needle: ramp(':-=+*#%@'),
    snow: ramp('.:-+*'),
    trunk: ramp(':|!#%'),
    ornament: ramp('.:oO0@'),
    ribbon: ramp('=+*#'),
} as const;

export const BITS = ramp('01');

export const pickGlyph = (glyphs: Uint8Array, level: number): number =>
    glyphs[clamp(Math.floor(level * glyphs.length), 0, glyphs.length - 1)];

const quantize = (channel: number): number => clamp(Math.floor(channel * 15 + 0.5), 0, 15);

export const colorKey = (glyph: number, red: number, green: number, blue: number): number =>
    glyph * 4096 + ((quantize(red) << 8) | (quantize(green) << 4) | quantize(blue));

const PAGE_COLUMNS = 16;
const PAGE_ROWS = 16;
const PAGE_SLOTS = PAGE_COLUMNS * PAGE_ROWS;
const MAX_PAGES = 32;

interface AtlasPage {
    canvas: HTMLCanvasElement;
    context: CanvasRenderingContext2D;
}

export class GlyphAtlas {
    private readonly pages: AtlasPage[] = [];
    private readonly slots = new Map<number, number>();
    private readonly slotWidth: number;
    private readonly slotHeight: number;
    private readonly offsetX: number;
    private readonly offsetY: number;
    private readonly font: string;
    private nextSlot = 0;
    private queueKeys = new Int32Array(1024);
    private queuePositions = new Float32Array(2048);
    private queued = 0;

    constructor(cellWidth: number, cellHeight: number, fontFamily: string) {
        this.slotWidth = Math.ceil(cellWidth * 2);
        this.slotHeight = Math.ceil(cellHeight * 1.5);
        this.offsetX = Math.round((this.slotWidth - cellWidth) / 2);
        this.offsetY = Math.round((this.slotHeight - cellHeight) / 2);
        this.font = `700 ${Math.round(cellHeight * 1.12)}px ${fontFamily}`;
    }

    draw(target: CanvasRenderingContext2D, key: number, x: number, y: number): void {
        const slot = this.slots.get(key) ?? this.render(key);
        const local = slot % PAGE_SLOTS;
        const { slotWidth, slotHeight } = this;

        target.drawImage(
            this.pages[Math.floor(slot / PAGE_SLOTS)].canvas,
            (local % PAGE_COLUMNS) * slotWidth,
            Math.floor(local / PAGE_COLUMNS) * slotHeight,
            slotWidth,
            slotHeight,
            x - this.offsetX,
            y - this.offsetY,
            slotWidth,
            slotHeight
        );
    }

    queue(key: number, x: number, y: number): void {
        if (this.queued === this.queueKeys.length) {
            const keys = new Int32Array(this.queued * 2);
            const positions = new Float32Array(this.queued * 4);

            keys.set(this.queueKeys);
            positions.set(this.queuePositions);
            this.queueKeys = keys;
            this.queuePositions = positions;
        }

        this.prime(key);
        this.queueKeys[this.queued] = key;
        this.queuePositions[this.queued * 2] = x;
        this.queuePositions[this.queued * 2 + 1] = y;
        this.queued += 1;
    }

    flush(target: CanvasRenderingContext2D): void {
        const { queueKeys, queuePositions } = this;

        for (let index = 0; index < this.queued; index++) {
            this.draw(
                target,
                queueKeys[index],
                queuePositions[index * 2],
                queuePositions[index * 2 + 1]
            );
        }

        this.queued = 0;
    }

    prime(key: number): boolean {
        if (this.slots.has(key)) {
            return false;
        }

        this.render(key);

        return true;
    }

    private render(key: number): number {
        if (this.nextSlot >= PAGE_SLOTS * MAX_PAGES) {
            this.slots.clear();
            this.nextSlot = 0;

            for (const page of this.pages) {
                page.context.clearRect(0, 0, page.canvas.width, page.canvas.height);
            }
        }

        const slot = this.nextSlot;
        const local = slot % PAGE_SLOTS;
        const { context } = this.page(Math.floor(slot / PAGE_SLOTS));
        const glyph = Math.floor(key / 4096);
        const color = key % 4096;
        const red = (color >> 8) * 17;
        const green = ((color >> 4) & 15) * 17;
        const blue = (color & 15) * 17;
        const x = (local % PAGE_COLUMNS) * this.slotWidth;
        const y = Math.floor(local / PAGE_COLUMNS) * this.slotHeight;

        context.fillStyle = `rgb(${red} ${green} ${blue})`;
        context.fillText(GLYPHS.charAt(glyph), x + this.slotWidth / 2, y + this.slotHeight / 2);
        this.slots.set(key, slot);
        this.nextSlot += 1;

        return slot;
    }

    private page(index: number): AtlasPage {
        const existing = this.pages[index];

        if (existing) {
            return existing;
        }

        const canvas = createCanvas(this.slotWidth * PAGE_COLUMNS, this.slotHeight * PAGE_ROWS);
        const context = getContext2d(canvas);

        context.font = this.font;
        context.textAlign = 'center';
        context.textBaseline = 'middle';

        const page = { canvas, context };

        this.pages[index] = page;

        return page;
    }
}
