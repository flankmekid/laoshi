import type { QueueItem, ReviewQueue, SkillItem } from './types';

export type ReviewItem = QueueItem | SkillItem;

export const QUEUE = '/api/review/queue';
const GAP = 4;

export const isSkill = (item: ReviewItem): item is SkillItem => 'skill_card_id' in item;

/**
 * Show a forgotten card again after a few others. The server does this with its learning
 * steps, so the device only does it when the server could not be reached.
 */
export function repeatLater(items: ReviewItem[], index: number): ReviewItem[] {
	const card = items[index];
	const again = { ...card, version: card.version + 1, reps: card.reps + 1 };
	const at = Math.min(items.length, index + 1 + GAP);
	return [...items.slice(0, at), again, ...items.slice(at)];
}

/** The queue as it is after some answers, kept for opening the app without a connection. */
export function queueLeft(queue: ReviewQueue, left: ReviewItem[]): ReviewQueue {
	const words = left.filter((item): item is QueueItem => !isSkill(item));
	const due = words.filter((item) => item.reps > 0);
	const fresh = words.filter((item) => item.reps === 0);
	return {
		...queue,
		due,
		new: fresh,
		items: left,
		counts: {
			...queue.counts,
			due_total: due.length,
			skills_due: left.length - words.length,
			new_returned: fresh.length
		}
	};
}
