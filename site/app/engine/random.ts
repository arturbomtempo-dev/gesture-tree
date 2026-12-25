export interface Random {
    next(): number;
    range(min: number, max: number): number;
    integer(max: number): number;
    gaussian(): number;
    pick<T>(items: readonly T[]): T;
}

export function createRandom(seed: number): Random {
    let state = seed >>> 0;
    let spare: number | null = null;

    const next = (): number => {
        state = (state + 0x6d2b79f5) >>> 0;

        let value = state;

        value = Math.imul(value ^ (value >>> 15), value | 1);
        value ^= value + Math.imul(value ^ (value >>> 7), value | 61);

        return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
    };

    const gaussian = (): number => {
        if (spare !== null) {
            const value = spare;

            spare = null;

            return value;
        }

        const u = 1 - next();
        const v = next();
        const magnitude = Math.sqrt(-2 * Math.log(u));

        spare = magnitude * Math.sin(2 * Math.PI * v);

        return magnitude * Math.cos(2 * Math.PI * v);
    };

    const integer = (max: number): number => Math.floor(next() * max);

    return {
        next,
        gaussian,
        integer,
        range: (min, max) => min + (max - min) * next(),
        pick: (items) => items[integer(items.length)] as (typeof items)[number],
    };
}
