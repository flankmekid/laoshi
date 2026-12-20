import type { Line, Skill, Token, Word } from './types';

interface Scored {
	skill: Skill;
	/** The word that this exercise is evidence for. */
	word: string;
	prompt: string;
	why: string;
}
export type ChooseStep = Scored & {
	kind: 'choose' | 'listen';
	hint?: string;
	/** Spoken instead of shown. */
	say?: string;
	say_tokens?: Token[];
	options: string[];
	answer: string;
};
export type OrderStep = Scored & { kind: 'order'; tiles: string[]; answer: string[]; end: string };

export interface Exchange {
	them: Line;
	replies: (Line & { good: boolean; why?: string })[];
}

/** `part` titles a short stretch of a longer lesson, on its first step. */
export type Step = { id?: string; part?: string } & (
	| { kind: 'words'; title: string; note: string; words?: string[] }
	| { kind: 'grammar'; title: string; explain: string; examples: Line[] }
	| ChooseStep
	| OrderStep
	| { kind: 'write'; character: string; word: string; note: string }
	| {
			kind: 'reading';
			title: string;
			title_en?: string;
			lines: Line[];
			questions: { prompt: string; options: string[]; answer: string; english?: string; pinyin?: string; glosses?: string[] }[];
	  }
	| { kind: 'signs'; title: string; note: string; signs: Line[] }
	| {
			kind: 'roleplay';
			category: string;
			topic: string;
			setting: string;
			exchanges: Exchange[];
	  }
	| { kind: 'recap'; points: string[] }
);

export interface Lesson {
	id: string;
	band?: number;
	title: string;
	title_zh: string;
	objectives: string[];
	words: Word[];
	steps: Step[];
	/** Step ids in the order that progress was counted before steps had ids. */
	legacy_steps?: string[];
}

/** Find a saved place. Older versions of the app saved a number instead of an id. */
export function stepAt(lesson: Lesson, saved: string | number | undefined): number {
	const id = typeof saved === 'number' && lesson.legacy_steps ? lesson.legacy_steps[saved] : saved;
	const index = typeof id === 'number' ? id : lesson.steps.findIndex((step) => id && step.id === id);
	return Math.min(Math.max(index, 0), lesson.steps.length - 1);
}

/** Page older cached lessons without shifting the stored exercise indexes. */
export function wordGroups(words: Word[], subset?: string[]): Word[][] {
	const selected = subset ? subset.flatMap((hanzi) => words.find((word) => word.hanzi === hanzi) ?? []) : words;
	const groups: Word[][] = [];
	for (let i = 0; i < selected.length; i += 3) groups.push(selected.slice(i, i + 3));
	return groups;
}

/** Characters whose strokes a lesson needs, so they can be saved with it. */
export const charactersIn = (lesson: Lesson): string[] =>
	lesson.steps.flatMap((step) => (step.kind === 'write' ? [step.character] : []));

/** Everything a lesson or reading can say out loud. */
export function spokenIn(value: unknown): string[] {
	const found = new Set<string>();
	const visit = (item: unknown) => {
		if (Array.isArray(item)) return item.forEach(visit);
		if (!item || typeof item !== 'object') return;
		for (const [key, inner] of Object.entries(item)) {
			if (typeof inner !== 'string') visit(inner);
			else if (key === 'zh' || key === 'say' || key === 'hanzi') found.add(inner);
		}
	};
	visit(value);
	return [...found];
}
