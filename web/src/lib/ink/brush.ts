import type { InkPoint, InkStroke } from './strokes';

export interface InkSettings {
	brush: 'brush' | 'pen';
	size: number;
	color: keyof typeof COLORS;
	grid: 'rice' | 'cross' | 'none';
	paper: keyof typeof PAPERS;
	seal?: 'none' | keyof typeof SEALS;
}

export const DEFAULT_INK: InkSettings = {
	brush: 'brush',
	size: 0.5,
	color: 'ink',
	grid: 'rice',
	paper: 'xuan'
};

export const COLORS = {
	ink: '#22261f', cinnabar: '#b23a26', jade: '#2e6b5b',
	indigo: '#263f85', plum: '#782c60', amber: '#844314'
};
const NIGHT_COLORS: typeof COLORS = {
	ink: '#f3eadc', cinnabar: '#f08a78', jade: '#88c9b2',
	indigo: '#a5baff', plum: '#f2a6d8', amber: '#ffcb66'
};
export const SEALS = {
	yue: { glyph: '月', fill: COLORS.cinnabar },
	spring: { glyph: '春', fill: COLORS.jade }
};
export const PAPERS = {
	plain: { fill: '#fffdf8', line: '#22261f' },
	xuan: { fill: '#f3e6cb', line: '#8b2c1c' },
	night: { fill: '#1d1a16', line: '#d8b577' },
	moon: { fill: '#d5dfe6', line: '#4f6d84' },
	bamboo: { fill: '#dbead6', line: '#285941' },
	peach: { fill: '#ffe1d8', line: '#944027' }
};

export function inkColor(settings: InkSettings): string {
	return (settings.paper === 'night' ? NIGHT_COLORS : COLORS)[settings.color];
}

/**
 * Pressure for a pointer that does not report any. Mice and fingers send 0 or a flat
 * 0.5, so the speed of the line stands in: slow is heavy, fast is light.
 */
export function pressureOf(
	event: { pointerType: string; pressure: number },
	speed: number
): number {
	if (event.pointerType === 'pen' && event.pressure > 0) return event.pressure;
	return Math.max(0.25, Math.min(0.8, 0.8 - speed * 0.22));
}

/** Smooth the previous sample when its neighbour arrives, keeping the tip under the
 * pointer. Limit the correction to 0.6% of the square to preserve deliberate hooks. */
export function appendPoint(stroke: InkStroke, point: InkPoint): void {
	const a = stroke.at(-2);
	const b = stroke.at(-1);
	if (a && b) {
		const dx = (a[0] + point[0]) / 2 - b[0];
		const dy = (a[1] + point[1]) / 2 - b[1];
		const weight = Math.min(0.5, 0.006 / Math.hypot(dx, dy));
		stroke[stroke.length - 1] = [b[0] + dx * weight, b[1] + dy * weight, b[2]];
	}
	stroke.push(point);
}

function widthAt(point: InkPoint, settings: InkSettings, square: number): number {
	const base = square * (0.016 + settings.size * 0.05);
	return settings.brush === 'pen' ? base * 0.45 : base * (0.35 + point[2] * 1.1);
}

/** Draw in square pixels. The context must already be cleared. */
export function drawStrokes(
	context: CanvasRenderingContext2D,
	strokes: InkStroke[],
	settings: InkSettings,
	square: number
): void {
	const color = inkColor(settings);
	context.fillStyle = context.strokeStyle = color;
	context.lineCap = context.lineJoin = 'round';
	for (const stroke of strokes) {
		if (!stroke.length) continue;
		const [x, y] = stroke[0];
		context.beginPath();
		context.arc(x * square, y * square, widthAt(stroke[0], settings, square) / 2, 0, Math.PI * 2);
		context.fill();
		let width = widthAt(stroke[0], settings, square);
		for (let i = 1; i < stroke.length; i += 1) {
			// Ease the width so a change of pressure does not leave a step.
			width += (widthAt(stroke[i], settings, square) - width) * 0.4;
			context.lineWidth = width;
			context.beginPath();
			context.moveTo(stroke[i - 1][0] * square, stroke[i - 1][1] * square);
			context.lineTo(stroke[i][0] * square, stroke[i][1] * square);
			context.stroke();
		}
	}
}

export function drawPaper(
	context: CanvasRenderingContext2D,
	settings: InkSettings,
	square: number
): void {
	const paper = PAPERS[settings.paper];
	context.fillStyle = paper.fill;
	context.fillRect(0, 0, square, square);
	if (settings.grid === 'none') return;
	context.save();
	context.strokeStyle = paper.line;
	context.globalAlpha = 0.35;
	context.lineWidth = Math.max(1, square / 400);
	context.strokeRect(0, 0, square, square);
	context.setLineDash([square / 60, square / 60]);
	const lines = [
		[0, 0.5, 1, 0.5],
		[0.5, 0, 0.5, 1],
		...(settings.grid === 'rice' ? [[0, 0, 1, 1], [1, 0, 0, 1]] : [])
	];
	for (const [x1, y1, x2, y2] of lines) {
		context.beginPath();
		context.moveTo(x1 * square, y1 * square);
		context.lineTo(x2 * square, y2 * square);
		context.stroke();
	}
	context.restore();
}

function drawSeal(context: CanvasRenderingContext2D, square: number, seal: keyof typeof SEALS): void {
	const side = square * 0.1;
	const [x, y] = [square * 0.06, square * 0.84];
	context.fillStyle = SEALS[seal].fill;
	context.fillRect(x, y, side, side);
	context.fillStyle = '#fffdf8';
	context.font = `${side * 0.74}px "Songti SC", SimSun, serif`;
	context.textAlign = 'center';
	context.textBaseline = 'middle';
	context.fillText(SEALS[seal].glyph, x + side / 2, y + side / 2);
}

export function exportPng(
	strokes: InkStroke[],
	settings: InkSettings,
	seal: InkSettings['seal'],
	square = 1080
): Promise<Blob | null> {
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = square;
	const context = canvas.getContext('2d')!;
	drawPaper(context, { ...settings, grid: 'none' }, square);
	drawStrokes(context, strokes, settings, square);
	if (seal && seal !== 'none') drawSeal(context, square, seal);
	return new Promise((resolve) => canvas.toBlob(resolve, 'image/png'));
}

/** Smaller numbers for storage: 1/1000 of the square is finer than any screen shows. */
export const compact = (strokes: InkStroke[]): InkStroke[] =>
	strokes.map((stroke) =>
		stroke.map((point) => point.map((n) => Math.round(n * 1000) / 1000) as InkPoint)
	);
