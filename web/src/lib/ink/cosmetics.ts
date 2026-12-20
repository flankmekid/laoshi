import { DEFAULT_INK, type InkSettings } from './brush';

export const INKS = { indigo: 'Indigo', plum: 'Plum', amber: 'Amber' } as const;
export const SHEETS = { moon: 'Moonlit', bamboo: 'Bamboo', peach: 'Peach' } as const;

export interface Shop {
	coins: number;
	preview: boolean;
	items: { id: string; title: string; description: string; price: number; owned: boolean }[];
}

export const available = (shop: Shop) =>
	shop.items.filter((item) => item.owned || shop.preview).map((item) => item.id);

export const inkKey = (user: string) => 'laoshi-ink:' + user;

/** Retain free brush preferences from older versions, but only use unlocked cosmetics. */
export function readInk(storage: Pick<Storage, 'getItem'>, user: string, owned: string[]): InkSettings {
	let settings = { ...DEFAULT_INK };
	try {
		const raw = storage.getItem(inkKey(user)) ?? storage.getItem('laoshi-ink');
		if (raw) settings = { ...settings, ...JSON.parse(raw) };
	} catch {
		// Storage may be disabled or corrupt.
	}
	if (!['ink', 'cinnabar', 'jade'].includes(settings.color) && !owned.includes('ink-' + settings.color))
		settings.color = DEFAULT_INK.color;
	if (!['xuan', 'plain', 'night'].includes(settings.paper) && !owned.includes('paper-' + settings.paper))
		settings.paper = DEFAULT_INK.paper;
	settings.seal ??= owned.includes('seal-yue') ? 'yue' : 'none';
	if (!owned.includes('seal-' + settings.seal)) settings.seal = 'none';
	return settings;
}

export function toggleInk(settings: InkSettings, id: string, owned: string[]): InkSettings {
	if (!owned.includes(id)) return settings;
	for (const color of Object.keys(INKS) as (keyof typeof INKS)[]) {
		if (id === 'ink-' + color)
			return { ...settings, color: settings.color === color ? DEFAULT_INK.color : color };
	}
	for (const paper of Object.keys(SHEETS) as (keyof typeof SHEETS)[]) {
		if (id === 'paper-' + paper)
			return { ...settings, paper: settings.paper === paper ? DEFAULT_INK.paper : paper };
	}
	for (const seal of ['yue', 'spring'] as const) {
		if (id === 'seal-' + seal)
			return { ...settings, seal: settings.seal === seal ? 'none' : seal };
	}
	return settings;
}
