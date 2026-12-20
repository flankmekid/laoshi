import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { appendPoint, compact, pressureOf } from './brush';
import { COMPONENTS } from './components';
import { evaluate } from './evaluate';
import { hanziIn, parseCharacter, type InkStroke, type Point } from './strokes';

const DATA = 'node_modules/hanzi-writer-data/';
const character = (name: string) =>
	parseCharacter(name, JSON.parse(readFileSync(`${DATA}${name}.json`, 'utf8')));

const write = (lines: Point[][], change: (p: Point) => Point = (p) => p): InkStroke[] =>
	lines.map((line) => line.map((p) => [...change(p), 0.5] as [number, number, number]));

/** Repeatable hand tremor. */
const shaky = ([x, y]: Point): Point => [
	x + 0.018 * Math.sin(x * 37 + y * 11),
	y + 0.018 * Math.cos(x * 23 - y * 31)
];

const COMMON = ['人', '口', '水', '月', '亮', '好', '学', '我', '茶', '谢', '喜', '国'];

describe('legibility', () => {
	it('scores closeness gradually and treats writing from memory as position-independent', () => {
		const { lines } = character('好');
		const shifted = write(lines, ([x, y]) => [x + 0.04, y]);
		expect(evaluate(shifted, lines).score).toBe(100);
		const aligned = evaluate(shifted, lines, true);
		expect(aligned.score).toBeGreaterThan(0);
		expect(aligned.score).toBeLessThan(100);
		expect(evaluate(write(lines), lines, true).score).toBe(100);
		expect(evaluate([], lines).score).toBe(0);
	});

	it('penalizes excess ink even if every stroke is covered', () => {
		const { lines } = character('月');
		const report = evaluate(write([...lines, ...lines, ...lines]), lines);
		expect(report.score).toBeLessThan(50);
		expect(report.excessInk).toBe(true);
	});

	it.each(COMMON)('reads a shaky %s', (name) => {
		const { lines } = character(name);
		const report = evaluate(write(lines, shaky), lines);
		expect(report.legibility).toBe('clear');
		expect(report.order).toBe('standard');
	});

	it('does not depend on size or place when writing from memory', () => {
		const { lines } = character('好');
		const small = write(lines, ([x, y]) => [x * 0.4 + 0.5, y * 0.4 + 0.1]);
		expect(evaluate(small, lines).legibility).toBe('clear');
		expect(evaluate(small, lines, true).legibility).toBe('unclear');
	});

	it('does not depend on stroke order or direction', () => {
		const { lines } = character('月');
		const backwards = [...lines].reverse().map((line) => [...line].reverse());
		const report = evaluate(write(backwards), lines);
		expect(report.legibility).toBe('clear');
		expect(report.order).toBe('different');
		expect(report.score).toBe(100);
		expect(report.firstMoved).toBe(0);
	});

	it('accepts joined strokes and gives no order advice for them', () => {
		const { lines } = character('水');
		const joined = [[...lines[0]], [...lines[1]], [...lines[2], ...lines[3]]];
		const report = evaluate(write(joined), lines);
		expect(report.legibility).not.toBe('unclear');
		expect(report.order).toBeNull();
	});

	it('names the stroke that is missing', () => {
		const { lines } = character('我');
		const report = evaluate(write(lines.slice(0, -2)), lines, true);
		expect(report.legibility).not.toBe('clear');
		expect(report.missing.length).toBeGreaterThan(0);
		expect(report.score).toBeLessThan(100);
		expect(report.missing).toContain(report.weakest);
	});

	it('rejects another character, a scribble and an empty page', () => {
		const { lines } = character('好');
		expect(evaluate(write(character('月').lines), lines).legibility).not.toBe('clear');
		const scribble: Point[] = Array.from({ length: 400 }, (_, i) => [
			(i % 20) / 20,
			Math.floor(i / 20) / 20
		]);
		expect(evaluate(write([scribble]), lines).legibility).toBe('unclear');
		expect(evaluate([], lines).legibility).toBe('unclear');
	});
});

describe('brush stabilization', () => {
	it('softens jitter while preserving pressure, the start and the live tip', () => {
		const stroke: InkStroke = [];
		appendPoint(stroke, [0.1, 0.5, 0.2]);
		appendPoint(stroke, [0.2, 0.51, 0.3]);
		appendPoint(stroke, [0.3, 0.5, 0.4]);
		expect(stroke[0]).toEqual([0.1, 0.5, 0.2]);
		expect(stroke[1][1]).toBeCloseTo(0.505, 4);
		expect(stroke[1][2]).toBe(0.3);
		expect(stroke[2]).toEqual([0.3, 0.5, 0.4]);
	});

	it('limits smoothing on a sharp corner', () => {
		const stroke: InkStroke = [[0, 0, 1], [1, 0, 1]];
		appendPoint(stroke, [1, 1, 1]);
		expect(Math.hypot(1 - stroke[1][0], stroke[1][1])).toBeCloseTo(0.006, 5);
	});
});

describe('pressure', () => {
	it('uses a pencil and falls back to speed for mouse and touch', () => {
		expect(pressureOf({ pointerType: 'pen', pressure: 0.9 }, 5)).toBe(0.9);
		const slow = pressureOf({ pointerType: 'mouse', pressure: 0.5 }, 0);
		const fast = pressureOf({ pointerType: 'mouse', pressure: 0.5 }, 3);
		expect(slow).toBeGreaterThan(fast);
		expect(pressureOf({ pointerType: 'pen', pressure: 0 }, 0)).toBe(slow);
	});
});

it('finds the characters in mixed text', () => {
	expect(hanziIn('看 moon 月亮！')).toEqual(['看', '月', '亮']);
});

it('stores strokes compactly', () => {
	expect(compact([[[0.123456, 0.5, 1]]])).toEqual([[[0.123, 0.5, 1]]]);
});

it('has strokes for every component it names', () => {
	for (const [whole, parts] of Object.entries(COMPONENTS)) {
		for (const name of [whole, ...parts.map((part) => part[0])]) {
			expect(existsSync(`${DATA}${name}.json`), `${whole}: ${name}`).toBe(true);
		}
	}
});
