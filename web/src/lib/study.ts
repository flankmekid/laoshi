import type { Estimate, StudyBand, StudyProgress } from './types';

/** Where the device remembers the last day the warm-up was done or dismissed. */
export const WARMUP_DAY = 'warmup-day';

export interface BandBar {
	learning: number;
	/** Percent of the track. */
	known: number;
	practised: number;
	label: string;
}

/** Every practised word that is not known yet. */
export const learning = (band: StudyBand): number => band.tried + band.recalled + band.later;

export function bandBar(band: StudyBand): BandBar {
	const known = band.total ? (band.known / band.total) * 100 : 0;
	return {
		learning: learning(band),
		known,
		practised: Math.max(0, band.fraction * 100 - known),
		label: `HSK ${band.label}: ${learning(band)} learning, ${band.known} known, of ${band.total} words. Study progress ${percent(band.fraction)}.`
	};
}

/** One decimal. A small start never reads as nothing, and an unfinished band never as 100%. */
export function percent(fraction: number): string {
	if (fraction <= 0) return '0%';
	if (fraction >= 1) return '100%';
	if (fraction < 0.001) return '<0.1%';
	return `${Math.min(99.9, Math.round(fraction * 1000) / 10)}%`;
}

const words = (count: number) => `${count} ${count === 1 ? 'word' : 'words'}`;

export function todayLine({ recalled, practised, again }: StudyBand['today']): string | null {
	if (!recalled && !practised) return null;
	const line = !recalled
		? `Today you practised ${words(practised)}`
		: `Today you recalled ${words(recalled)}${practised ? ` and practised ${practised} more` : ''}`;
	if (!again) return `${line}.`;
	return again === recalled
		? `${line}, ${again === 1 ? 'and not for the first time' : 'all on another day than before'}.`
		: `${line}. ${again} had stayed with you from an earlier day.`;
}

/** Without study data only the known words are certain. */
export function knownOnly(estimate: Estimate): StudyProgress['bands'] {
	return estimate.bands.map((band) => ({
		...band,
		tried: band.learning,
		recalled: 0,
		later: 0,
		fraction: band.coverage,
		today: { recalled: 0, practised: 0, again: 0 }
	}));
}

/** The band that the level estimate is working towards. */
export function targetBand(estimate: Estimate): Estimate['bands'][number] | undefined {
	const band = Math.min(7, estimate.level + 1);
	return estimate.bands.find((item) => item.band === band);
}
