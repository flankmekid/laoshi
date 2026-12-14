import { describe, expect, it } from 'vitest';
import { DEFAULT_PROFILE_ICON, PROFILE_ICONS, profileIconId, profileIconValue } from './profileIcons';

describe('profile icons', () => {
	it('offers exactly twelve presets', () => {
		expect(PROFILE_ICONS).toHaveLength(12);
		expect(new Set(PROFILE_ICONS.map((icon) => icon.id)).size).toBe(12);
	});

	it('round-trips a preset through the profile field', () => {
		for (const icon of PROFILE_ICONS) {
			expect(profileIconId(profileIconValue(icon.id))).toBe(icon.id);
		}
		expect(profileIconId(null)).toBe(DEFAULT_PROFILE_ICON);
		expect(profileIconId('preset:not-real')).toBe(DEFAULT_PROFILE_ICON);
	});
});
