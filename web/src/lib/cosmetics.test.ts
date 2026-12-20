import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { DESK, FRAMES, itemId, lookPicture, OUTFITS, shelves, toggleLook, tryOn, type Look } from './cosmetics';

const look: Look = { outfit: 'rain', desk: 'none', frame: 'koi' };
const ids = [
	...Object.keys(OUTFITS).slice(1),
	...Object.keys(DESK).slice(1).map((choice) => itemId('desk', choice)),
	...Object.keys(FRAMES).slice(1).map((choice) => itemId('frame', choice))
];

describe('cosmetics', () => {
	it('has a picture for every item', () => {
		for (const id of ids) expect(existsSync('static' + lookPicture(id)), id).toBe(true);
	});

	it('puts items on and takes them off', () => {
		expect(toggleLook(look, 'hanfu')).toEqual({ outfit: 'hanfu' });
		expect(toggleLook(look, 'rain')).toEqual({ outfit: 'calligraphy' });
		expect(toggleLook(look, 'desk-cat')).toEqual({ desk: 'cat' });
		expect(toggleLook(look, 'frame-koi')).toEqual({ frame: 'none' });
		expect(toggleLook(look, 'ink-plum')).toBeNull();
	});

	it('tries on items that change the look', () => {
		expect(tryOn('hanfu')).toEqual({ outfit: 'hanfu' });
		expect(tryOn('desk-cat')).toEqual({ desk: 'cat' });
		expect(tryOn('ink-plum')).toEqual({});
	});

	it('sorts the shop into shelves, cheapest first', () => {
		const items = ['room-fireflies', 'hanfu', 'desk-cat', 'ink-plum', 'rain'].map((id, i) => ({ id, price: 50 - i }));
		expect(shelves(items).map((shelf) => [shelf.name, ...shelf.items.map((item) => item.id)])).toEqual([
			['Outfits', 'rain', 'hanfu'], ['Desk', 'desk-cat'], ['Ink', 'ink-plum'], ['Window', 'room-fireflies']
		]);
	});
});
