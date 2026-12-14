import type { BandStat, Estimate } from './types';

export interface HskBar {
	band: number;
	known: number;
	learning: number;
	total: number;
	knownWidth: number;
	learningWidth: number;
	label: string;
}

/**
 * The two-tone HSK bar: solid for known words in the next band, light for
 * learning words (reviewed at least once, not yet known) in that same band.
 * The level calculation itself still uses known words only.
 */
export function hskBar(estimate: Estimate | null | undefined): HskBar | null {
	if (!estimate) return null;
	const band = Math.min(7, estimate.level + 1);
	const stat: BandStat | undefined = estimate.bands.find((item) => item.band === band);
	if (!stat) return null;
	const knownWidth = Math.min(100, Math.max(0, estimate.progress * 100));
	const learningWidth = stat.total
		? Math.min(100 - knownWidth, Math.max(0, (stat.learning / stat.total) * 100))
		: 0;
	return {
		band,
		known: stat.known,
		learning: stat.learning,
		total: stat.total,
		knownWidth,
		learningWidth,
		label: `${stat.known} known · ${stat.learning} learning`
	};
}
