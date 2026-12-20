import type { Look } from './cosmetics';
import type { Room } from './yue/assets';

export type Expression =
	| 'neutral'
	| 'happy'
	| 'thinking'
	| 'surprised'
	| 'proud'
	| 'gentle_disappointed';

export const EXPRESSIONS: Expression[] = [
	'neutral',
	'happy',
	'thinking',
	'surprised',
	'proud',
	'gentle_disappointed'
];

export interface TeachingStyle {
	correction_strictness: 'inline' | 'summary';
	pace: number;
	switch_speed: number;
}

export interface UserSettings {
	new_words_per_day: number;
	known_stability_days: number;
	learning_steps: string;
	voice_enabled: boolean;
	stt_provider: string;
	tts_provider: string;
	llm_model: string | null;
	autoplay_word_on_reveal: boolean;
	theme: ThemePreference;
	translations: TranslationPreference;
	onboarding_step: OnboardingStep;
	onboarding_completed: boolean;
	placement_band: number;
	chat_words_per_day: number;
	skill_focus: Skill[];
	pinyin: 'all' | 'new' | 'tap';
	script: 'simplified' | 'traditional';
	ui_immersion: 'off' | 'partial' | 'full';
	familiarity: 'reserved' | 'friendly' | 'playful';
	memory_enabled: boolean;
	teacher_messages: boolean;
	web_lookup: boolean;
	outfit: Look['outfit'];
	desk: Look['desk'];
	wall: Look['wall'];
	frame: Look['frame'];
	room: Room;
}

export type Skill =
	| 'recognition'
	| 'meaning'
	| 'listening'
	| 'pronunciation'
	| 'production'
	| 'context'
	| 'handwriting';

export type ThemePreference = 'light' | 'dark' | 'system';
export type TranslationPreference = 'auto' | 'always' | 'tap' | 'off';
export type TranslationMode = 'always' | 'tap' | 'off';
export type OnboardingStep =
	| 'theme'
	| 'profile'
	| 'placement'
	| 'style'
	| 'laoshi'
	| 'goal'
	| 'finish'
	| 'done';

export interface Character {
	id: string;
	name: string;
	personality: string;
	teaching_style: TeachingStyle;
	voice_id: string | null;
	avatar_parts: Record<string, unknown>;
	active: boolean;
	created_at?: string;
}

export interface AppUser {
	id: string;
	email?: string | null;
	display_name?: string | null;
	avatar_url?: string | null;
}

export interface BandStat {
	band: number;
	label: string;
	total: number;
	known: number;
	learning: number;
	coverage: number;
}

export interface Estimate {
	level: number;
	label: string;
	progress: number;
	only_chinese: boolean;
	bands: BandStat[];
}

export interface Me {
	user: AppUser;
	settings: UserSettings;
	character: Character;
	estimate: Estimate;
	/** Ids of every keepsake, such as known-50. Copies saved by older versions have none. */
	keepsakes?: string[];
	translation_mode: TranslationMode;
}

export interface Token {
	text: string;
	lang: 'zh' | 'en' | 'punct' | 'space' | 'other' | string;
	kind?: string;
	word_id?: number | null;
	traditional?: string | null;
	pinyin?: string | null;
	meanings?: string[];
	hsk_band?: number | null;
	known?: boolean;
	is_target?: boolean;
	is_new?: boolean;
	over_allowance?: boolean;
}

export interface Word {
	id: number;
	hanzi: string;
	traditional?: string | null;
	pinyin: string;
	pinyin_numbered?: string | null;
	meanings: string[];
	hsk_band?: number | null;
	hsk_label?: string | null;
	frequency_rank?: number | null;
	source?: string;
	pos?: string[];
	example_zh?: string | null;
	example_pinyin?: string | null;
	example_en?: string | null;
	user_word_id?: number | null;
	in_deck?: boolean;
	known?: boolean;
	state?: number;
	due?: string;
	reps?: number;
	lapses?: number;
	last_rating?: number | null;
	added_from?: string | null;
	times?: number;
}

export interface QueueItem {
	user_word_id: number;
	word: Word;
	state: number;
	step?: number | null;
	stability?: number | null;
	difficulty?: number | null;
	due: string;
	reps: number;
	lapses: number;
	known: boolean;
	last_rating?: number | null;
	version: number;
	added_from: string;
	intervals?: Record<string, number>;
}

export interface Correction {
	original?: string;
	corrected?: string;
	category?: string | null;
	note?: string;
}

export interface Message {
	id: number;
	session_id?: string | null;
	role: 'user' | 'assistant' | 'system' | string;
	text: string;
	translation?: string | null;
	tokens: Token[];
	audio_url?: string | null;
	expression?: string | null;
	extra?: {
		type?: string;
		corrections?: Correction[];
		tips?: { text: string; note: string }[];
		sources?: Source[];
		[index: string]: unknown;
	};
	created_at?: string;
	turn_id?: string | null;
	part?: number;
	images?: { url: string; width: number; height: number }[];
}

export interface SessionInfo {
	id: string;
	kind: string;
	mode?: 'free' | 'roleplay';
	opened_by?: 'learner' | 'teacher';
	unread?: boolean;
	topic?: string | null;
	title?: string | null;
	started_at?: string;
	ended_at?: string | null;
	summary?: string | null;
	meta?: Record<string, unknown>;
}

export interface ChatHistoryItem {
	id: string;
	title?: string | null;
	topic?: string | null;
	last_message?: string | null;
	last_message_at?: string | null;
	started_at?: string | null;
	ended_at?: string | null;
	mode: 'free' | 'roleplay';
	unread: boolean;
}

export interface ChatScenario {
	id: string;
	category: string;
	setting: string;
	laoshi_role: string;
	user_role: string;
	goal: string;
	key_words: string[];
	hsk_band: number;
	source: string;
}

export interface EndPayload {
	session_id: string;
	kind: string;
	summary?: string | null;
	corrections: Correction[];
	new_words: Word[];
	already_ended?: boolean;
	memories_saved?: number;
	warning?: string;
}

export interface TestItem {
	index: number;
	type: 'meaning' | 'reading' | 'listening' | 'word_order';
	prompt: string;
	choices?: string[];
	tokens?: string[];
	audio_url?: string | null;
}

export interface TestStart {
	id: string;
	band: number;
	label: string;
	kind: string;
	created_at?: string;
	items: TestItem[];
}

export interface TestResultItem {
	index: number;
	type: string;
	word_id?: number | null;
	correct: boolean;
	answer: number | string | null;
	expected: string;
}

export interface TestResult {
	test_id: string;
	result_id?: number;
	band?: number;
	score: number;
	passed: boolean;
	correct: number;
	total: number;
	items: TestResultItem[];
	created_at?: string;
}

export interface PlacementStart {
	test_id: string;
	item: TestItem;
	band: number;
	answered: number;
}

export interface PlacementAnswerResult {
	correct: boolean;
	finished: boolean;
	answered?: number;
	item?: TestItem;
	band?: number;
	band_label?: string;
	result_band?: number;
	label?: string;
	starting_band?: number;
	starting_label?: string;
	words_added?: { inserted: number; updated: number; skipped: number };
}

export interface PlacementResultInfo {
	result_band: number;
	label: string;
	starting_band: number;
	starting_label: string;
}

export interface OnboardingGreeting {
	reply: string;
	translation?: string | null;
	expression?: string | null;
	tokens: Token[];
	audio_url?: string | null;
	level: number;
	label: string;
}

export interface Voice {
	id: string;
	name?: string;
	provider?: string;
	language?: string;
	description?: string;
}

export interface IdleLine {
	id: number;
	text: string;
	translation?: string | null;
	tokens: Token[];
	expression: string;
	band: number;
	audio_url?: string | null;
}

export interface ExtractedWord {
	hanzi: string;
	pinyin: string;
	english: string;
	meanings?: string[];
	word_id?: number | null;
	in_dictionary?: boolean;
}

export type ToneStatus = 'correct' | 'close' | 'wrong' | 'unclear';

export interface TonePoint {
	t: number;
	st: number;
}

export interface ToneSyllable {
	char: string;
	pinyin: string;
	pinyin_numbered?: string;
	expected_tone: number;
	predicted_tone: number | null;
	status: ToneStatus;
	score: number;
	confidence: number;
	start: number;
	end: number;
	points: TonePoint[];
}

export interface ToneReport {
	experimental: boolean;
	provider: string;
	accuracy: number;
	pitch_scale: { min: number; max: number };
	syllables: ToneSyllable[];
}

export interface Source {
	title: string;
	url: string;
	site: string;
}

export interface Exercise {
	skill: Skill;
	word: Word;
	word_id: number;
	prompt?: string;
	hint?: string;
	answer: string;
	options?: string[];
}

/** A due check for one skill. It sits in the same queue as the word cards. */
export interface SkillItem {
	skill_card_id: number;
	skill: Skill;
	character: string | null;
	word: Word | null;
	due: string;
	reps: number;
	version: number;
	intervals: Record<string, number>;
	exercise?: Exercise;
}

export interface ReviewQueue {
	due: QueueItem[];
	new: QueueItem[];
	items: (QueueItem | SkillItem)[];
	counts: {
		due_total: number;
		due_returned: number;
		skills_due: number;
		postponed: number;
		new_on_deck: number;
		new_returned: number;
		remaining_new: number;
		new_per_day: number;
	};
	learning_later: { count: number; next_due: string | null; next_in_seconds: number | null };
	days_away: number;
	offer_diagnostic: boolean;
}

/** The teacher's answer to one practice sentence. */
export interface PracticeFeedback {
	correct: boolean;
	corrected_sentence: string | null;
	note: string;
}

export interface Suggestion {
	id: number;
	status: 'suggested' | 'approved' | 'skipped';
	context: string;
	encounters: number;
	lookups: number;
	session_id: string | null;
	word: Word;
}

export interface ReviewSummary {
	reviews: number;
	minutes: number;
	skills: number;
	unaided_characters: number;
	ratings: Record<string, number>;
	hardest: Pick<Word, 'id' | 'hanzi' | 'pinyin' | 'meanings'>[];
}

export interface LessonCard {
	id: string;
	band?: number;
	title: string;
	title_zh: string;
	summary: string;
	minutes: number;
	steps: number;
	progress: {
		status: 'started' | 'skipped' | 'complete';
		step: number;
		step_id?: string;
		/** Where that step sits in a lesson long enough to be split up. */
		part?: { number: number; of: number; title: string } | null;
		completed_at?: string | null;
	} | null;
}

export interface ReadingCard {
	id: string;
	kind: 'poem' | 'reading';
	title: string;
	title_en: string;
	author: string;
	era: string;
	level: number;
}

/** A line of reviewed Mandarin with its words already split. */
export interface Line {
	zh: string;
	en: string;
	tokens: Token[];
	modern?: string;
}

export interface Reading extends ReadingCard {
	lines: Line[];
	note: string;
	literary: { zh: string; modern: string; en: string }[];
	words: Word[];
	characters: string[];
}

export interface Quest {
	id: string;
	title: string;
	progress: number;
	goal: number;
	done: boolean;
	claimed: boolean;
	xp: number;
	coins: number;
}

export interface StudyDay {
	/** Like 2026-12-20, in the study time zone. */
	date: string;
	studied: boolean;
	today: boolean;
}

export interface StudyBand {
	band: number;
	label: string;
	total: number;
	/** Each word is counted once, at its highest stage. */
	tried: number;
	recalled: number;
	later: number;
	known: number;
	/** Weighted share of the band, from 0 to 1. */
	fraction: number;
	today: { recalled: number; practised: number; again: number };
}

export interface StudyProgress {
	weights: Record<'tried' | 'recalled' | 'later' | 'known', number>;
	bands: StudyBand[];
}

export interface Keepsake {
	id: string;
	kind: 'recalled' | 'known' | 'level' | 'letter';
	number: number;
	title: string;
	coins: number;
	words: { id: number; hanzi: string; pinyin: string; meaning: string }[];
	reached_at: string;
	seen: boolean;
}

export interface Progress {
	receipt: { title: string; coins: number; xp: number }[];
	studied_today: boolean;
	/** Monday to Sunday. Copies saved by older versions have none. */
	week?: StudyDay[];
	xp: number;
	coins: number;
	level: number;
	level_start: number;
	next_level: number;
	streak: { current: number; best: number; total_days: number };
	daily: Quest[];
	weekly: Quest[];
	achievements: Quest[];
	scenes: number;
	skills: Partial<Record<Skill, { unaided: number; attempts: number }>>;
	unlocked: string[];
}
