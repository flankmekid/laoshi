import { isYue } from './personality';
import type { Outcome } from './offline/events';
import type { Character } from './types';

export const PERFECT_FROM = 5;

export interface Checked {
	outcome: Pick<Outcome, 'result' | 'assistance'>;
	/** The app judged the answer, not the learner. */
	checked: boolean;
}

/** At least five checked answers, all right the first time, with no hints or skips. */
export function isPerfect(answers: Checked[], skipped = 0): boolean {
	return (
		skipped === 0 &&
		answers.filter((answer) => answer.checked).length >= PERFECT_FROM &&
		answers.every(
			({ outcome, checked }) =>
				outcome.assistance === 'none' && (checked ? outcome.result === 'success' : outcome.result !== 'fail')
		)
	);
}

/** What a set of flashcards can honestly say. The learner rated them, so it is never "perfect". */
export function cardsLabel(cards: { id: string; remembered: boolean }[]): string {
	const distinct = new Set(cards.map((card) => card.id)).size;
	if (distinct > 1 && cards.every((card) => card.remembered)) {
		return `You remembered all ${distinct} cards`;
	}
	return distinct === 1 ? '1 card reviewed' : `${distinct} cards reviewed`;
}

const YUE = [
	'That’s today’s page. I’ll keep your place.',
	'Good. Put the pen down and let it settle.',
	'The kettle’s on. You’ve earned the good cup.',
	'You did the hard part. I only turned the pages.',
	'Quiet work counts. I noticed.'
];

/** One written line for the end of a session. It is never spoken. */
export function closingLine(
	character: Pick<Character, 'personality'> | undefined,
	perfect: boolean,
	day = new Date().getDate()
): string {
	if (!character || !isYue(character.personality)) {
		return perfect ? 'Every answer right the first time.' : 'Good work today.';
	}
	return perfect ? 'Not one slip. I checked twice.' : YUE[day % YUE.length];
}
