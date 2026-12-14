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
	voice_enabled: boolean;
	stt_provider: string;
	tts_provider: string;
	llm_model: string | null;
}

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
	tokens: Token[];
	audio_url?: string | null;
	expression?: string | null;
	extra?: {
		type?: string;
		corrections?: Correction[];
		grade?: PracticeGrade;
		[index: string]: unknown;
	};
	created_at?: string;
}

export interface SessionInfo {
	id: string;
	kind: string;
	topic?: string | null;
	started_at?: string;
	ended_at?: string | null;
	summary?: string | null;
	meta?: Record<string, unknown>;
}

export interface PracticePrompt {
	index: number;
	message_id?: number;
	text: string;
	tokens: Token[];
	target_word_ids: number[];
}

export interface PracticeGrade {
	correct: boolean;
	corrected_sentence?: string | null;
	mistake_category?: string | null;
	note?: string;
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
