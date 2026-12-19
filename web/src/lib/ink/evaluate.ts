import type { InkStroke, Point } from './strokes';

export interface InkReport {
	/** Can someone read it? Depends only on the shape, never on order or brush. */
	legibility: 'clear' | 'uncertain' | 'unclear';
	/** Reference strokes that the ink barely covers. */
	missing: number[];
	/** Separate advice about order. Null when the strokes cannot be told apart. */
	order: 'standard' | 'different' | null;
	/** First reference stroke drawn out of turn. */
	firstMoved: number | null;
}

const STEP = 0.02;
const NEAR = 0.075;
const SAMPLES = 16;

const distance = (a: Point, b: Point): number => Math.hypot(a[0] - b[0], a[1] - b[1]);

function length(line: Point[]): number {
	let total = 0;
	for (let i = 1; i < line.length; i += 1) total += distance(line[i - 1], line[i]);
	return total;
}

/** `count` points at equal distances along a line. */
function resample(line: Point[], count: number): Point[] {
	const total = length(line);
	if (total === 0 || count < 2) return Array.from({ length: Math.max(1, count) }, () => line[0]);
	const gap = total / (count - 1);
	const out: Point[] = [line[0]];
	let walked = 0;
	for (let i = 1; i < line.length; i += 1) {
		const [from, to] = [line[i - 1], line[i]];
		const part = distance(from, to);
		while (out.length < count - 1 && walked + part >= gap * out.length) {
			const t = (gap * out.length - walked) / part;
			out.push([from[0] + (to[0] - from[0]) * t, from[1] + (to[1] - from[1]) * t]);
		}
		walked += part;
	}
	while (out.length < count) out.push(line[line.length - 1]);
	return out;
}

const sample = (line: Point[]): Point[] =>
	resample(line, Math.max(2, Math.ceil(length(line) / STEP)));

/** Share of `points` that have something from `target` close by. */
function covered(points: Point[], target: Point[]): number {
	if (!points.length) return 0;
	const hits = points.filter((point) => target.some((other) => distance(point, other) <= NEAR));
	return hits.length / points.length;
}

function bounds(lines: Point[][]) {
	const xs = lines.flat().map((p) => p[0]);
	const ys = lines.flat().map((p) => p[1]);
	const [left, right] = [Math.min(...xs), Math.max(...xs)];
	const [top, bottom] = [Math.min(...ys), Math.max(...ys)];
	return {
		x: (left + right) / 2,
		y: (top + bottom) / 2,
		size: Math.max(right - left, bottom - top, 0.01)
	};
}

/** Move and scale the ink onto the reference, so a small or shifted character still counts. */
function fit(ink: Point[][], reference: Point[][]): Point[][] {
	const [from, to] = [bounds(ink), bounds(reference)];
	const scale = to.size / from.size;
	return ink.map((line) =>
		line.map(([x, y]): Point => [(x - from.x) * scale + to.x, (y - from.y) * scale + to.y])
	);
}

function strokeDistance(a: Point[], b: Point[]): number {
	const [first, second] = [resample(a, SAMPLES), resample(b, SAMPLES)];
	const mean = (other: Point[]) =>
		first.reduce((sum, point, i) => sum + distance(point, other[i]), 0) / SAMPLES;
	// Direction is not judged here, so a stroke drawn backwards still finds its partner.
	return Math.min(mean(second), mean([...second].reverse()));
}

/** Pair ink strokes with reference strokes, best matches first. Order plays no part. */
export function matchStrokes(ink: Point[][], reference: Point[][]): (number | null)[] {
	const pairs = ink.flatMap((a, i) =>
		reference.map((b, j) => ({ i, j, cost: strokeDistance(a, b) }))
	);
	pairs.sort((a, b) => a.cost - b.cost);
	const matched: (number | null)[] = ink.map(() => null);
	const used = new Set<number>();
	for (const { i, j, cost } of pairs) {
		if (cost > 0.16 || matched[i] !== null || used.has(j)) continue;
		matched[i] = j;
		used.add(j);
	}
	return matched;
}

/** `aligned` is for tracing, where the place on the square is part of the task. */
export function evaluate(
	strokes: InkStroke[],
	reference: Point[][],
	aligned = false
): InkReport {
	const drawn = strokes
		.filter((stroke) => stroke.length)
		.map((stroke) => stroke.map(([x, y]): Point => [x, y]));
	if (!drawn.length) {
		const missing = reference.map((_, index) => index);
		return { legibility: 'unclear', missing, order: null, firstMoved: null };
	}
	const ink = aligned ? drawn : fit(drawn, reference);
	const inkPoints = ink.flatMap(sample);
	const perStroke = reference.map((line) => covered(sample(line), inkPoints));
	const coverage = covered(reference.flatMap(sample), inkPoints);
	const precision = covered(inkPoints, reference.flatMap(sample));
	const missing = perStroke.flatMap((share, index) => (share < 0.5 ? [index] : []));

	// A scribble covers everything, but it needs far more ink than the character has.
	const amount =
		ink.reduce((sum, line) => sum + length(line), 0) /
		reference.reduce((sum, line) => sum + length(line), 0);
	const scribbled = amount > 1.9;

	let legibility: InkReport['legibility'] = 'uncertain';
	if (!scribbled && !missing.length && coverage >= 0.88 && precision >= 0.85) legibility = 'clear';
	else if (scribbled || coverage < 0.6 || precision < 0.55) legibility = 'unclear';

	const matched = matchStrokes(ink, reference);
	const paired = matched.filter((index): index is number => index !== null);
	if (paired.length !== reference.length || ink.length !== reference.length) {
		// Joined or extra strokes are normal handwriting. There is no order to compare.
		return { legibility, missing, order: null, firstMoved: null };
	}
	const moved = paired.findIndex((index, position) => index !== position);
	return {
		legibility,
		missing,
		order: moved < 0 ? 'standard' : 'different',
		firstMoved: moved < 0 ? null : moved
	};
}
