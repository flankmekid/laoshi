import {
	PERSONALITY_PRESETS,
	personalityPreset,
	personalityPresetIdForText
} from './personality';
import type { PersonalityPresetId } from './personality';
import type { Character, OnboardingStep } from './types';

export const ONBOARDING_STEPS: Exclude<OnboardingStep, 'done'>[] = [
	'theme',
	'profile',
	'placement',
	'style',
	'laoshi',
	'goal',
	'finish'
];

export function stepIndex(step: OnboardingStep): number {
	const index = ONBOARDING_STEPS.indexOf(step as Exclude<OnboardingStep, 'done'>);
	return index < 0 ? 0 : index;
}

export type MistakeTiming = 'inline' | 'summary';
export type TutorVibe = 'chill' | 'precise' | 'strict' | 'curious';
export type Exposure = 'slow' | 'steady' | 'fast';
export type LessonPace = 'gentle' | 'steady' | 'brisk';

export interface StyleAnswers {
	mistake: MistakeTiming;
	vibe: TutorVibe;
	exposure: Exposure;
	pace: LessonPace;
}

export interface StyleOption {
	value: string;
	label: string;
}

export interface StyleQuestion {
	id: keyof StyleAnswers;
	prompt: string;
	options: StyleOption[];
}

export const STYLE_QUESTIONS: StyleQuestion[] = [
	{
		id: 'mistake',
		prompt: 'When I make a mistake, I want my teacher to…',
		options: [
			{ value: 'inline', label: 'Fix it at once' },
			{ value: 'summary', label: 'Let me keep talking' }
		]
	},
	{
		id: 'vibe',
		prompt: 'I like a tutor who is…',
		options: [
			{ value: 'chill', label: 'Chill' },
			{ value: 'precise', label: 'Precise' },
			{ value: 'strict', label: 'Strict' },
			{ value: 'curious', label: 'Curious' }
		]
	},
	{
		id: 'exposure',
		prompt: 'How much new Chinese should show up in chat?',
		options: [
			{ value: 'slow', label: 'Slowly' },
			{ value: 'steady', label: 'A steady mix' },
			{ value: 'fast', label: 'As soon as possible' }
		]
	},
	{
		id: 'pace',
		prompt: 'How should lessons feel?',
		options: [
			{ value: 'gentle', label: 'Calm and gentle' },
			{ value: 'steady', label: 'Balanced' },
			{ value: 'brisk', label: 'Brisk' }
		]
	}
];

const VIBE_TO_PRESET: Record<TutorVibe, PersonalityPresetId> = {
	chill: 'warm',
	precise: 'calm',
	strict: 'strict',
	curious: 'curious'
};

const EXPOSURE_TO_SWITCH: Record<Exposure, number> = {
	slow: 0.25,
	steady: 0.5,
	fast: 0.8
};

const PACE_TO_VALUE: Record<LessonPace, number> = {
	gentle: 0.3,
	steady: 0.5,
	brisk: 0.75
};

export interface StyleResult {
	presetId: PersonalityPresetId;
	label: string;
	personality: string;
	correction_strictness: MistakeTiming;
	switch_speed: number;
	pace: number;
}

export function styleResult(answers: StyleAnswers): StyleResult {
	const preset = personalityPreset(VIBE_TO_PRESET[answers.vibe] ?? 'warm');
	return {
		presetId: preset.id,
		label: preset.label,
		personality: preset.text,
		correction_strictness: answers.mistake === 'summary' ? 'summary' : 'inline',
		switch_speed: EXPOSURE_TO_SWITCH[answers.exposure] ?? 0.5,
		pace: PACE_TO_VALUE[answers.pace] ?? 0.5
	};
}

export function styleAnswersFromCharacter(character: Character): StyleAnswers {
	const style = character.teaching_style;
	const presetId = personalityPresetIdForText(character.personality);
	const vibe: TutorVibe =
		presetId === 'calm'
			? 'precise'
			: presetId === 'strict'
				? 'strict'
				: presetId === 'curious'
					? 'curious'
					: 'chill';
	const exposure: Exposure =
		style.switch_speed >= 0.7 ? 'fast' : style.switch_speed <= 0.35 ? 'slow' : 'steady';
	const pace: LessonPace =
		style.pace >= 0.65 ? 'brisk' : style.pace <= 0.38 ? 'gentle' : 'steady';
	return {
		mistake: style.correction_strictness === 'summary' ? 'summary' : 'inline',
		vibe,
		exposure,
		pace
	};
}

export const PERSONALITY_PRESET_OPTIONS = PERSONALITY_PRESETS;
