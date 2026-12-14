import { describe, expect, it } from 'vitest';
import { hskBar } from './hskProgress';
import type { Estimate } from './types';

function estimate(known2: number, learning2: number, level = 1): Estimate {
	return {
		level,
		label: `HSK ${level}`,
		progress: known2 / 100,
		only_chinese: false,
		bands: [
			{ band: 1, label: '1', total: 100, known: 100, learning: 0, coverage: 1 },
			{ band: 2, label: '2', total: 100, known: known2, learning: learning2, coverage: known2 / 100 }
		] as Estimate['bands']
	};
}

describe('two-tone HSK bar', () => {
	it('shows the next band known and learning counts', () => {
		const bar = hskBar(estimate(12, 40));
		expect(bar?.band).toBe(2);
		expect(bar?.known).toBe(12);
		expect(bar?.learning).toBe(40);
		expect(bar?.label).toBe('12 known · 40 learning');
		expect(bar?.knownWidth).toBeCloseTo(12);
		expect(bar?.learningWidth).toBeCloseTo(40);
	});

	it('updates when the review session refreshes the profile estimate', () => {
		const before = hskBar(estimate(12, 40));
		// A completed review adds one known word and removes it from learning.
		const after = hskBar(estimate(13, 40));
		expect(before?.known).toBe(12);
		expect(after?.known).toBe(13);
		expect(after?.label).toBe('13 known · 40 learning');
	});
});
