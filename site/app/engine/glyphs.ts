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

const SHEET_COLUMNS = 64;
const MAX_SHEET_ROWS = 128;
const MAX_SHEET_HEIGHT = 4096;

export class GlyphAtlas {
    private readonly sheet: HTMLCanvasElement;
    private readonly context: CanvasRenderingContext2D;
    private readonly slots = new Map<number, number>();
    private readonly slotWidth: number;
    private readonly slotHeight: number;
    private readonly offsetX: number;
    private readonly offsetY: number;
    private readonly capacity: number;

    constructor(cellWidth: number, cellHeight: number, fontFamily: string) {
        this.slotWidth = Math.ceil(cellWidth * 2);
        this.slotHeight = Math.ceil(cellHeight * 1.5);
        this.offsetX = Math.round((this.slotWidth - cellWidth) / 2);
        this.offsetY = Math.round((this.slotHeight - cellHeight) / 2);

        const rows = Math.min(MAX_SHEET_ROWS, Math.floor(MAX_SHEET_HEIGHT / this.slotHeight));

        this.capacity = SHEET_COLUMNS * rows;
        this.sheet = createCanvas(this.slotWidth * SHEET_COLUMNS, this.slotHeight * rows);
        this.context = getContext2d(this.sheet);
        this.context.font = `700 ${Math.round(cellHeight * 1.12)}px ${fontFamily}`;
        this.context.textAlign = 'center';
        this.context.textBaseline = 'middle';
    }

    draw(target: CanvasRenderingContext2D, key: number, x: number, y: number): void {
        const slot = this.slots.get(key) ?? this.render(key);
        const { slotWidth, slotHeight } = this;

        target.drawImage(
            this.sheet,
            (slot % SHEET_COLUMNS) * slotWidth,
            Math.floor(slot / SHEET_COLUMNS) * slotHeight,
            slotWidth,
            slotHeight,
            x - this.offsetX,
            y - this.offsetY,
            slotWidth,
            slotHeight
        );
    }

    prime(key: number): boolean {
        if (this.slots.has(key)) {
            return false;
        }

        this.render(key);

        return true;
    }

    private render(key: number): number {
        if (this.slots.size >= this.capacity) {
            this.slots.clear();
            this.context.clearRect(0, 0, this.sheet.width, this.sheet.height);
        }

        const slot = this.slots.size;
        const glyph = Math.floor(key / 4096);
        const color = key % 4096;
        const red = (color >> 8) * 17;
        const green = ((color >> 4) & 15) * 17;
        const blue = (color & 15) * 17;
        const x = (slot % SHEET_COLUMNS) * this.slotWidth;
        const y = Math.floor(slot / SHEET_COLUMNS) * this.slotHeight;

        this.context.fillStyle = `rgb(${red} ${green} ${blue})`;
        this.context.fillText(
            GLYPHS.charAt(glyph),
            x + this.slotWidth / 2,
            y + this.slotHeight / 2
        );
        this.slots.set(key, slot);

        return slot;
    }
}
