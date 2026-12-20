import { describe, expect, it } from 'vitest';
import { cardsLabel, closingLine, isPerfect, type Checked } from './recap';

const right: Checked = { outcome: { result: 'success', assistance: 'none' }, checked: true };
const five = [right, right, right, right, right];

describe('a perfect set', () => {
	it('needs five checked answers, all right, with no hints or skips', () => {
		expect(isPerfect(five)).toBe(true);
		expect(isPerfect([])).toBe(false);
		expect(isPerfect(five.slice(1))).toBe(false);
		expect(isPerfect(five, 1)).toBe(false);
		expect(isPerfect([...five, { ...right, outcome: { result: 'fail', assistance: 'none' } }])).toBe(false);
		expect(isPerfect([...five, { ...right, outcome: { result: 'success', assistance: 'hint' } }])).toBe(false);
	});

	it('does not count answers that the learner judged', () => {
		const own = { ...right, checked: false };
		expect(isPerfect([own, own, own, own, own])).toBe(false);
		expect(isPerfect([...five, own])).toBe(true);
	});
});

describe('flashcard recap', () => {
	const card = (id: string, remembered = true) => ({ id, remembered });
	it('claims every card only when each one was remembered', () => {
		expect(cardsLabel([card('a'), card('b')])).toBe('You remembered all 2 cards');
		expect(cardsLabel([card('a', false), card('a'), card('b')])).toBe('2 cards reviewed');
		expect(cardsLabel([card('a'), card('a')])).toBe('1 card reviewed');
	});
});

it('keeps Yue’s voice for Yue', () => {
	expect(closingLine({ personality: 'A retired pirate.' }, false)).toBe('Good work today.');
	expect(closingLine(undefined, true)).toBe('Every answer right the first time.');
	expect(closingLine({ personality: '' }, true)).toContain('I checked twice');
});
