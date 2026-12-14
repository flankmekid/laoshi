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
}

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
	translation_mode: TranslationMode;
}

export interface Token {
	text: string;
	lang: 'zh' | 'en' | 'punct' | 'space' | 'other' | string;
	kind?: string;
	word_id?: number | null;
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
		[index: string]: unknown;
	};
	created_at?: string;
}

export interface SessionInfo {
	id: string;
	kind: string;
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
	gender?: string;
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
