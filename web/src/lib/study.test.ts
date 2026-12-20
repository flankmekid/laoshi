import { describe, expect, it } from 'vitest';
import { bandBar, knownOnly, percent, targetBand, todayLine } from './study';
import type { Estimate, StudyBand } from './types';

const band = (over: Partial<StudyBand> = {}): StudyBand => ({
	band: 1, label: '1', total: 300, tried: 0, recalled: 0, later: 0, known: 0, fraction: 0,
	today: { recalled: 0, practised: 0, again: 0 }, ...over
});

describe('band bar', () => {
	it('fills by weight while the text counts words', () => {
		const bar = bandBar(band({ recalled: 10, fraction: 3.5 / 300 }));
		expect(bar.learning).toBe(10);
		expect(bar.known).toBe(0);
		expect(bar.practised).toBeCloseTo(1.167, 2);
		expect(bar.label).toContain('10 learning, 0 known, of 300 words');
	});

	it('splits known and practised words without overlap', () => {
		const bar = bandBar(band({ later: 30, known: 30, fraction: (19.5 + 30) / 300 }));
		expect(bar.known).toBe(10);
		expect(bar.practised).toBeCloseTo(6.5);
	});

	it('handles an empty band, a full band and one word of thousands', () => {
		expect(bandBar(band({ total: 0 }))).toMatchObject({ known: 0, practised: 0 });
		expect(bandBar(band({ known: 300, fraction: 1 }))).toMatchObject({ known: 100, practised: 0 });
		expect(bandBar(band({ total: 5584, tried: 1, fraction: 0.1 / 5584 })).practised).toBeGreaterThan(0);
	});
});

describe('percent', () => {
	it('never hides a start and never finishes early', () => {
		expect([0, 0.00002, 0.01167, 0.65, 0.9999, 1].map(percent)).toEqual([
			'0%', '<0.1%', '1.2%', '65%', '99.9%', '100%'
		]);
	});
});

describe('today line', () => {
	it('counts each word once', () => {
		expect(todayLine({ recalled: 0, practised: 0, again: 0 })).toBeNull();
		expect(todayLine({ recalled: 8, practised: 2, again: 0 })).toBe('Today you recalled 8 words and practised 2 more.');
		expect(todayLine({ recalled: 0, practised: 1, again: 0 })).toBe('Today you practised 1 word.');
		expect(todayLine({ recalled: 5, practised: 0, again: 5 })).toBe('Today you recalled 5 words, all on another day than before.');
		expect(todayLine({ recalled: 5, practised: 0, again: 2 })).toContain('2 had stayed with you');
	});
});

describe('without study data', () => {
	const estimate = {
		level: 1, label: 'HSK 1', progress: 0.12, only_chinese: false,
		bands: [
			{ band: 1, label: '1', total: 100, known: 80, learning: 5, coverage: 0.8 },
			{ band: 2, label: '2', total: 100, known: 12, learning: 40, coverage: 0.12 }
		]
	} as Estimate;

	it('shows known words and gives no credit it cannot prove', () => {
		const bar = bandBar(knownOnly(estimate)[1]);
		expect(bar.learning).toBe(40);
		expect(bar.known).toBe(12);
		expect(bar.practised).toBe(0);
	});

	it('names the band above the estimate, up to the last one', () => {
		expect(targetBand(estimate)?.band).toBe(2);
		expect(targetBand({ ...estimate, level: 7, bands: [{ ...estimate.bands[0], band: 7 }] })?.band).toBe(7);
	});
});
