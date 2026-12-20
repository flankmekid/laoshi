import { describe, expect, it } from 'vitest';
import { nextAction, suggestedLesson } from './next';
import { queueLeft, repeatLater, type ReviewItem } from './review';
import type { LessonCard, ReviewQueue } from './types';

const card = (id: number, reps = 1) =>
	({ user_word_id: id, version: 2, reps, word: { id, hanzi: '月' } }) as unknown as ReviewItem;
const skill = (id: number) =>
	({ skill_card_id: id, skill: 'listening', version: 1, reps: 3 }) as unknown as ReviewItem;

const queue = (over: Partial<ReviewQueue['counts']> = {}, days = 0) =>
	({
		counts: { due_total: 0, skills_due: 0, new_returned: 0, ...over },
		days_away: days
	}) as ReviewQueue;
const lesson = (status?: 'started' | 'complete') =>
	({
		id: 'food',
		title: 'Ordering food',
		title_zh: '点菜',
		minutes: 15,
		progress: status ? { status, step: 2 } : null
	}) as LessonCard;

describe('offline repeats', () => {
	it('brings a forgotten card back after four others, with the next version', () => {
		const items = [1, 2, 3, 4, 5, 6].map((id) => card(id));
		const after = repeatLater(items, 0);
		expect(after).toHaveLength(7);
		expect(after[5]).toMatchObject({ user_word_id: 1, version: 3 });
		expect(items).toHaveLength(6);
	});

	it('puts it last when few cards are left', () => {
		expect(repeatLater([card(1), card(2)], 1)[2]).toMatchObject({ user_word_id: 2 });
	});

	it('keeps only unanswered cards in the saved queue', () => {
		const left = queueLeft(queue({ due_total: 9 }), [card(1), card(2, 0), skill(3)]);
		expect(left.counts).toMatchObject({ due_total: 1, new_returned: 1, skills_due: 1 });
		expect(left.items).toHaveLength(3);
	});
});

describe('suggested lesson', () => {
	const path = (first?: 'complete') => [
		{ ...lesson(first), id: 'one', band: 1 },
		{ ...lesson(), id: 'two', band: 2 }
	];

	it('finishes the current band before the next one', () => {
		expect(suggestedLesson(path(), 1)?.id).toBe('one');
		expect(suggestedLesson(path('complete'), 1)?.id).toBe('two');
	});
});

describe('next action', () => {
	it('puts due cards before everything else', () => {
		expect(nextAction(queue({ due_total: 12, skills_due: 3 }), [lesson('started')], 2)).toMatchObject(
			{ href: '/revise', title: 'Review 15 cards' }
		);
	});

	it('does not scold after a break', () => {
		expect(nextAction(queue({ due_total: 80 }, 20), [], 0).detail).toContain('five minutes');
	});

	it('continues an open lesson, then chat words, then new words, then a fresh lesson', () => {
		expect(nextAction(queue({ new_returned: 5 }), [lesson('started')], 2).href).toBe('/learn/food');
		expect(nextAction(queue({ new_returned: 5 }), [lesson()], 2).title).toContain('from chat');
		expect(nextAction(queue({ new_returned: 5 }), [lesson()], 0).title).toBe('Learn 5 new words');
		expect(nextAction(queue(), [lesson()], 0).title).toBe('Start 点菜');
		expect(nextAction(null, [lesson('complete')], 0).href).toBe('/learn');
	});
});
