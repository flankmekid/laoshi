export const OUTFITS = {
	calligraphy: 'Calligraphy studio',
	moonlight: 'Moonlight',
	rain: 'Rainy day',
	weekend: 'Weekend',
	winter: 'Winter coat',
	festival: 'Festival',
	hanfu: 'Hanfu'
} as const;

export const DESK = {
	none: 'Just her mug and book',
	teapot: 'Clay teapot',
	brushes: 'Brush stand',
	bonsai: 'Little pine',
	goldfish: 'Goldfish bowl',
	radio: 'Cassette radio',
	cat: 'Sleeping cat'
} as const;

export const FRAMES = {
	none: 'No frame',
	clouds: 'Clouds',
	bamboo: 'Bamboo',
	lattice: 'Lattice',
	koi: 'Koi',
	plum: 'Plum blossom',
	moon: 'Moon phases'
} as const;

export type Outfit = keyof typeof OUTFITS;
export type DeskItem = keyof typeof DESK;
export type Frame = keyof typeof FRAMES;

/** Cosmetics that are kept with the profile. Inks, papers, seals and fireflies stay on the device. */
export interface Look {
	outfit: Outfit;
	desk: DeskItem;
	frame: Frame;
}

const FREE: Look = { outfit: 'calligraphy', desk: 'none', frame: 'none' };
const ART = '/yue/v1/';

export const itemId = (kind: keyof Look, choice: string) =>
	kind === 'outfit' ? choice : `${kind}-${choice}`;

function place(id: string): { kind: keyof Look; choice: string } | null {
	if (id in OUTFITS) return { kind: 'outfit', choice: id };
	const [kind, choice] = id.split('-');
	return kind === 'desk' || kind === 'frame' ? { kind, choice } : null;
}

/** The part of the look an item changes, to try it on. */
export function tryOn(id: string): Partial<Look> {
	const item = place(id);
	return item ? { [item.kind]: item.choice } : {};
}

export const wearing = (look: Look, id: string): boolean => {
	const item = place(id);
	return !!item && look[item.kind] === item.choice;
};

/** The profile change that puts an item on, or takes it off again. Null for device cosmetics. */
export function toggleLook(look: Look, id: string): Partial<Look> | null {
	const item = place(id);
	if (!item) return null;
	return { [item.kind]: wearing(look, id) ? FREE[item.kind] : item.choice };
}

export function lookPicture(id: string): string | null {
	const item = place(id);
	if (!item || item.choice === 'none') return null;
	if (item.choice === FREE.outfit) return ART + 'thumb.webp';
	return ART + (item.kind === 'outfit' ? `${id}/thumb.webp` : `${item.kind}/${item.choice}.webp`);
}

export const GROUPS = ['Outfits', 'Desk', 'Profile frames', 'Ink', 'Window'] as const;
export type Group = (typeof GROUPS)[number];

function groupOf(id: string): Group {
	const kind = place(id)?.kind;
	if (kind) return ({ outfit: 'Outfits', desk: 'Desk', frame: 'Profile frames' } as const)[kind];
	return id.startsWith('room-') ? 'Window' : 'Ink';
}

export const shelves = <T extends { id: string; price: number }>(items: T[]) =>
	GROUPS.map((name) => ({
		name,
		items: items.filter((item) => groupOf(item.id) === name).sort((a, b) => a.price - b.price)
	})).filter((shelf) => shelf.items.length);
