import { describe, expect, it } from 'vitest';
import { selectedVoices, voiceIdFor } from './voices';

const catalog = [
	{ id: 'af_bella', language: 'en' },
	{ id: 'zm_yunxi', language: 'zh' }
];

describe('character voices', () => {
	it('keeps existing English voices in the English picker', () => {
		expect(selectedVoices('af_bella', catalog)).toEqual({ zh: '', en: 'af_bella' });
	});

	it('round trips a pair and supports resetting either language independently', () => {
		const selection = { zh: 'zm_yunxi', en: 'af_bella' };
		expect(voiceIdFor(selection)).toBe('zm_yunxi|af_bella');
		expect(selectedVoices(voiceIdFor(selection), catalog)).toEqual(selection);
		expect(voiceIdFor({ ...selection, zh: '' })).toBe('af_bella');
		expect(voiceIdFor({ ...selection, en: '' })).toBe('zm_yunxi');
		expect(voiceIdFor({ zh: '', en: '' })).toBe('');
	});

	it('displays defaults for voices from another provider', () => {
		expect(selectedVoices('zh-CN-YunxiNeural|en-US-GuyNeural', catalog)).toEqual({ zh: '', en: '' });
	});
});
