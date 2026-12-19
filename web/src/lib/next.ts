import type { LessonCard, ReviewQueue } from './types';

export interface NextAction {
	href: string;
	title: string;
	detail: string;
}

/** The one thing worth doing next. Cards that are due always come first. */
export function nextAction(
	queue: Pick<ReviewQueue, 'counts' | 'days_away'> | null,
	lessons: LessonCard[],
	suggestions: number
): NextAction {
	const counts = queue?.counts;
	const due = (counts?.due_total ?? 0) + (counts?.skills_due ?? 0);
	if (queue && due > 0) {
		const minutes = Math.max(1, Math.round((due * 12) / 60));
		return {
			href: '/revise',
			title: `Review ${due} ${due === 1 ? 'card' : 'cards'}`,
			detail:
				queue.days_away >= 7
					? 'Start with five minutes. The rest can wait.'
					: `About ${minutes} min`
		};
	}
	const open = lessons.find((lesson) => lesson.progress?.status === 'started');
	if (open) {
		return { href: `/learn/${open.id}`, title: `Continue ${open.title_zh}`, detail: open.title };
	}
	if (suggestions > 0) {
		return {
			href: '/revise',
			title: `${suggestions} new ${suggestions === 1 ? 'word' : 'words'} from chat`,
			detail: 'Choose which ones to learn'
		};
	}
	if (counts && counts.new_returned > 0) {
		return {
			href: '/revise',
			title: `Learn ${counts.new_returned} new ${counts.new_returned === 1 ? 'word' : 'words'}`,
			detail: 'Nothing else is due'
		};
	}
	const fresh = lessons.find((lesson) => !lesson.progress);
	if (fresh) {
		return {
			href: `/learn/${fresh.id}`,
			title: `Start ${fresh.title_zh}`,
			detail: `${fresh.title}, ${fresh.minutes} min`
		};
	}
	return { href: '/learn', title: 'Read something short', detail: 'You are done for today' };
}
