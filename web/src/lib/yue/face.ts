/** Draws one finished frame of Yue at the artwork's own size. */

export type Eyes = 'open' | 'half' | 'closed';
export type Mouth = 'rest' | 'parted' | 'open';

/** x, y, width, height inside the atlas. */
type Frame = [number, number, number, number];

export interface PoseFace {
	eyes: { at: [number, number]; half: Frame; closed: Frame };
	mouth: { at: [number, number]; rest: Frame; parted: Frame; open: Frame };
}

export interface FaceAtlas {
	image: string;
	poses: Record<string, PoseFace>;
}

export const CANVAS = { width: 896, height: 1184 };

type Context = CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;

/**
 * Always starts from the untouched pose, so patches never pile up. The rest mouth is
 * drawn even in silence because the pose art has its own mouth underneath. Open eyes
 * are the pose art itself.
 */
export function composite(
	context: Context,
	base: CanvasImageSource,
	atlas: CanvasImageSource | null,
	face: PoseFace | null,
	eyes: Eyes,
	mouth: Mouth
): void {
	context.clearRect(0, 0, CANVAS.width, CANVAS.height);
	context.drawImage(base, 0, 0);
	if (!atlas || !face) return;
	if (eyes !== 'open') patch(context, atlas, face.eyes[eyes], face.eyes.at);
	patch(context, atlas, face.mouth[mouth], face.mouth.at);
}

function patch(
	context: Context,
	atlas: CanvasImageSource,
	[x, y, width, height]: Frame,
	[left, top]: [number, number]
): void {
	context.drawImage(atlas, x, y, width, height, left, top, width, height);
}
