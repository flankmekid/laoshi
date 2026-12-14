export const PROFILE_ICONS = [
	{ id: 'seal', label: 'Seal' },
	{ id: 'panda', label: 'Panda' },
	{ id: 'bamboo', label: 'Bamboo' },
	{ id: 'tea', label: 'Tea' },
	{ id: 'lantern', label: 'Lantern' },
	{ id: 'crane', label: 'Crane' },
	{ id: 'koi', label: 'Koi' },
	{ id: 'moon', label: 'Moon' },
	{ id: 'cloud', label: 'Cloud' },
	{ id: 'peak', label: 'Peak' },
	{ id: 'plum', label: 'Plum blossom' },
	{ id: 'orchid', label: 'Orchid' }
] as const;

export type ProfileIconId = (typeof PROFILE_ICONS)[number]['id'];

export const DEFAULT_PROFILE_ICON: ProfileIconId = 'seal';

export function profileIconValue(id: ProfileIconId): string {
	return `preset:${id}`;
}

export function profileIconId(value: string | null | undefined): ProfileIconId {
	if (!value?.startsWith('preset:')) return DEFAULT_PROFILE_ICON;
	const id = value.slice('preset:'.length);
	return PROFILE_ICONS.some((icon) => icon.id === id) ? (id as ProfileIconId) : DEFAULT_PROFILE_ICON;
}
