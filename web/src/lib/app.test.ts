import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { Me } from './types';

const state = vi.hoisted(() => ({ response: null as Me | null }));

vi.mock('./api', () => ({
	api: vi.fn(async () => state.response)
}));

import { appState } from './app.svelte';
import { hskBar } from './hskProgress';

function me(known: number, learning: number): Me {
	return {
		user: { id: 'u1', email: 'owner@example.com', display_name: 'Owner' },
		settings: {
			new_words_per_day: 10,
			known_stability_days: 21,
			learning_steps: '1m 10m',
			voice_enabled: false,
			stt_provider: 'local',
			tts_provider: 'local',
			llm_model: null,
			autoplay_word_on_reveal: true,
			theme: 'system',
			translations: 'auto',
			onboarding_step: 'done',
			onboarding_completed: true,
			placement_band: 0,
			chat_words_per_day: 3,
			skill_focus: [],
			pinyin: 'all',
			script: 'simplified',
			ui_immersion: 'off',
			familiarity: 'friendly',
			memory_enabled: true,
			teacher_messages: true,
			web_lookup: true,
			outfit: 'calligraphy',
			desk: 'none',
			wall: 'none',
			frame: 'none',
			room: 'overcast'
		},
		character: {
			id: 'c1',
			name: 'Laoshi',
			personality: '',
			teaching_style: { correction_strictness: 'inline', pace: 0.5, switch_speed: 0.5 },
			voice_id: null,
			avatar_parts: {},
			active: true
		},
		translation_mode: 'always',
		estimate: {
			level: 1,
			label: 'HSK 1',
			progress: known / 100,
			only_chinese: false,
			bands: [
				{ band: 1, label: '1', total: 100, known: 100, learning: 0, coverage: 1 },
				{ band: 2, label: '2', total: 100, known, learning, coverage: known / 100 }
			]
		}
	};
}

describe('HSK bar after a review session', () => {
	beforeEach(() => {
		appState.clear();
	});

	it('picks up a new estimate through the app state without a page load', async () => {
		state.response = me(12, 40);
		await appState.load();
		expect(hskBar(appState.me?.estimate)?.label).toBe('12 known · 40 learning');

		// The review flow calls appState.load() when the sitting ends.
		state.response = me(13, 39);
		await appState.load();
		expect(hskBar(appState.me?.estimate)?.label).toBe('13 known · 39 learning');
	});
});
