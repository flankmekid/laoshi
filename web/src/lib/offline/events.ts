import type { Skill } from '../types';

export interface Attempt {
	skill: Skill;
	source: 'review' | 'practice' | 'lookup' | 'ink' | 'lesson' | 'reader';
	result: 'success' | 'partial' | 'fail' | 'exposure' | 'uncertain';
	assistance?: 'none' | 'hint' | 'translation' | 'trace' | 'lookup';
	word_id?: number | null;
	hanzi?: string;
	character?: string;
	rating?: number;
	version?: number;
	duration_ms?: number;
	session_id?: string | null;
	context?: string;
}

/** What one finished exercise says. The place where it happened adds the rest. */
export type Outcome = Pick<Attempt, 'result' | 'assistance' | 'rating' | 'duration_ms'>;

export interface NotebookDraft {
	kind: NoteKind;
	title: string;
	body?: string;
	word_id?: number | null;
	session_id?: string | null;
	data?: Record<string, unknown>;
}
export type NoteKind = 'word' | 'sentence' | 'song' | 'reading' | 'note';

/** Exactly one of these travels in an event. */
export type Change =
	| { review: { user_word_id: number; rating: number; version: number; duration_ms?: number } }
	| { attempt: Attempt }
	| {
			lesson: {
				lesson_id: string;
				step: number;
				step_id?: string;
				status: 'started' | 'skipped' | 'complete';
				results?: Record<string, boolean>;
			};
	  }
	| {
			ink: {
				id: string;
				mode: 'trace' | 'recall' | 'free';
				text: string;
				strokes: [number, number, number][][];
				settings: Record<string, unknown>;
			};
	  }
	| { notebook: NotebookDraft }
	| {
			deck: {
				items: { word_id?: number; hanzi?: string; pinyin?: string; meanings?: string[] }[];
				added_from: string;
			};
	  };

export type SyncEvent = Change & { event_id: string; occurred_at: string };

export function confirmed(result: SyncResult | null): boolean {
	return result?.status === 'applied' || result?.status === 'duplicate';
}

export interface SyncResult {
	event_id: string;
	status: 'applied' | 'duplicate' | 'conflict' | 'rejected' | 'error';
	detail?: string;
	card?: { id: number; version: number; due: string; state: number; reps: number };
}
