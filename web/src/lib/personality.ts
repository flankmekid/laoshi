export type PersonalityPresetId = 'warm' | 'calm' | 'strict' | 'curious';

export interface PersonalityPreset {
	id: PersonalityPresetId;
	label: string;
	text: string;
}

/** The API knows these texts too. Keep MANNER_PRESETS in api/app/services/prompts.py the same. */
export const PERSONALITY_PRESETS: PersonalityPreset[] = [
	{
		id: 'warm',
		label: 'Warm & playful',
		text: 'Warm, patient and playful. Loves small jokes and celebrates effort. Keeps replies short.'
	},
	{
		id: 'calm',
		label: 'Calm & precise',
		text: 'Calm and precise. Gives clear explanations and one correction at a time, without fuss.'
	},
	{
		id: 'strict',
		label: 'Strict coach',
		text: 'A strict but polite coach. Gives more precise corrections and holds you to higher standards, without changing how often practice is invited.'
	},
	{
		id: 'curious',
		label: 'Curious friend',
		text: 'A curious friend who asks follow-up questions and keeps the conversation on useful words.'
	}
];

/** Yue herself, in any of her manners. A rewritten personality is someone else. */
export function isYue(personality: string | null | undefined): boolean {
	const text = (personality ?? '').trim();
	return !text || PERSONALITY_PRESETS.some((preset) => preset.text === text);
}

export function personalityPreset(id: PersonalityPresetId): PersonalityPreset {
	return PERSONALITY_PRESETS.find((preset) => preset.id === id) ?? PERSONALITY_PRESETS[0];
}

export function personalityPresetIdForText(text: string | null | undefined): PersonalityPresetId {
	const match = PERSONALITY_PRESETS.find((preset) => preset.text === (text ?? '').trim());
	return match?.id ?? 'warm';
}
