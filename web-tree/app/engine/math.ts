export const TAU = Math.PI * 2;

export const clamp = (value: number, min: number, max: number): number =>
    Math.min(max, Math.max(min, value));

export const clamp01 = (value: number): number => clamp(value, 0, 1);

export const lerp = (from: number, to: number, amount: number): number =>
    from + (to - from) * amount;

export const fract = (value: number): number => value - Math.floor(value);

export const easeOutBack = (value: number, overshoot = 1.9): number => {
    const t = clamp01(value) - 1;

    return 1 + t * t * ((overshoot + 1) * t + overshoot);
};

export const easeInOutSine = (value: number): number =>
    0.5 - 0.5 * Math.cos(Math.PI * clamp01(value));
