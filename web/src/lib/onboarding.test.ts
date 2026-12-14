import { describe, expect, it } from 'vitest';
import { PERSONALITY_PRESETS, personalityPresetIdForText } from './personality';
import { ONBOARDING_STEPS, stepIndex, styleAnswersFromCharacter, styleResult } from './onboarding';
import type { Character } from './types';

function character(overrides: Partial<Character> = {}): Character {
	return {
		id: 'c1',
		name: 'Laoshi',
		personality: PERSONALITY_PRESETS[0].text,
		teaching_style: { correction_strictness: 'inline', pace: 0.5, switch_speed: 0.5 },
		voice_id: null,
		avatar_parts: {},
		active: true,
		...overrides
	};
}

describe('onboarding steps', () => {
	it('runs in the required order', () => {
		expect(ONBOARDING_STEPS).toEqual([
			'theme',
			'profile',
			'placement',
			'style',
			'laoshi',
			'goal',
			'finish'
		]);
		expect(stepIndex('theme')).toBe(0);
		expect(stepIndex('placement')).toBe(2);
		expect(stepIndex('finish')).toBe(6);
	});
});

describe('teaching style preferences', () => {
	it('maps answers to a personality preset, correction mode, and switch speed', () => {
		const result = styleResult({
			mistake: 'summary',
			vibe: 'strict',
			exposure: 'fast',
			pace: 'brisk'
		});
		expect(result.presetId).toBe('strict');
		expect(result.personality).toBe(PERSONALITY_PRESETS[2].text);
		expect(result.correction_strictness).toBe('summary');
		expect(result.switch_speed).toBeGreaterThan(0.5);
		expect(result.pace).toBeGreaterThan(0.5);
	});

	it('round-trips an existing character into answers', () => {
		const answers = styleAnswersFromCharacter(
			character({
				personality: PERSONALITY_PRESETS[1].text,
				teaching_style: { correction_strictness: 'summary', pace: 0.75, switch_speed: 0.8 }
			})
		);
		expect(answers).toEqual({
			mistake: 'summary',
			vibe: 'precise',
			exposure: 'fast',
			pace: 'brisk'
		});
	});

	it('falls back to the warm preset for custom personality text', () => {
		expect(personalityPresetIdForText('A custom tutor')).toBe('warm');
	});
});
