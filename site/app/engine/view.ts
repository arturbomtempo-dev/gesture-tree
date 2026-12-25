export interface View {
    width: number;
    height: number;
    pixelRatio: number;
    cellWidth: number;
    cellHeight: number;
    columns: number;
    rows: number;
    scale: number;
    centerX: number;
    centerY: number;
    pivot: number;
    distance: number;
}

export interface Camera {
    cosYaw: number;
    sinYaw: number;
    cosPitch: number;
    sinPitch: number;
}

export interface Projection {
    x: number;
    y: number;
    depth: number;
}

const ROWS_PER_HEIGHT = 92;
const COLUMNS_PER_WIDTH = 52;
const MIN_CELL = 6;
const GLYPH_ASPECT = 0.6;
const TREE_HEIGHT = 1.3;
const TREE_WIDTH = 1.45;

export function fitView(cssWidth: number, cssHeight: number, pixelRatio: number): View {
    const width = Math.round(cssWidth * pixelRatio);
    const height = Math.round(cssHeight * pixelRatio);
    const cssCell = Math.max(
        MIN_CELL,
        Math.min(cssHeight / ROWS_PER_HEIGHT, cssWidth / COLUMNS_PER_WIDTH)
    );
    const cellHeight = Math.max(MIN_CELL, Math.round(cssCell * pixelRatio));
    const cellWidth = Math.max(4, Math.round(cellHeight * GLYPH_ASPECT));

    return {
        width,
        height,
        pixelRatio,
        cellWidth,
        cellHeight,
        columns: Math.ceil(width / cellWidth),
        rows: Math.ceil(height / cellHeight),
        scale: Math.min((height * 0.64) / TREE_HEIGHT, (width * 0.86) / TREE_WIDTH),
        centerX: width / 2,
        centerY: height * 0.53,
        pivot: 0.52,
        distance: 3.2,
    };
}

export function treeCellArea(view: View): number {
    const columns = (view.scale * TREE_WIDTH) / view.cellWidth;
    const rows = (view.scale * TREE_HEIGHT) / view.cellHeight;

    return columns * rows;
}

export const createCamera = (yaw: number, pitch: number): Camera => ({
    cosYaw: Math.cos(yaw),
    sinYaw: Math.sin(yaw),
    cosPitch: Math.cos(pitch),
    sinPitch: Math.sin(pitch),
});

export function project(
    view: View,
    camera: Camera,
    x: number,
    y: number,
    z: number,
    out: Projection
): Projection {
    const rotatedX = x * camera.cosYaw + z * camera.sinYaw;
    const rotatedZ = -x * camera.sinYaw + z * camera.cosYaw;
    const lifted = y - view.pivot;
    const screenY = lifted * camera.cosPitch + rotatedZ * camera.sinPitch;
    const depth = rotatedZ * camera.cosPitch - lifted * camera.sinPitch;
    const perspective = view.distance / (view.distance + depth);

    out.x = view.centerX + rotatedX * perspective * view.scale;
    out.y = view.centerY - screenY * perspective * view.scale;
    out.depth = depth;

    return out;
}
