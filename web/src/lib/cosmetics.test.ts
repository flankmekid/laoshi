import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { DESK, FRAMES, itemId, lookPicture, OUTFITS, shelves, toggleLook, tryOn, WALL, type Look } from './cosmetics';

const look: Look = { outfit: 'rain', desk: 'none', wall: 'none', frame: 'koi' };
const ids = [
	...Object.keys(OUTFITS).slice(1),
	...Object.keys(DESK).slice(1).map((choice) => itemId('desk', choice)),
	...Object.keys(WALL).slice(1).map((choice) => itemId('wall', choice)),
	...Object.keys(FRAMES).slice(1).map((choice) => itemId('frame', choice))
];

describe('cosmetics', () => {
	it('has a picture for every item', () => {
		for (const id of ids) expect(existsSync('static' + lookPicture(id)?.split('?')[0]), id).toBe(true);
		expect(lookPicture('wall-calligraphy')).toBe('/yue/v1/wall/calligraphy.webp');
	});

	it('puts items on and takes them off', () => {
		expect(toggleLook(look, 'hanfu')).toEqual({ outfit: 'hanfu' });
		expect(toggleLook(look, 'rain')).toEqual({ outfit: 'calligraphy' });
		expect(toggleLook(look, 'desk-tiger')).toEqual({ desk: 'tiger' });
		expect(toggleLook(look, 'frame-koi')).toEqual({ frame: 'none' });
		expect(toggleLook(look, 'ink-plum')).toBeNull();
	});

	it('tries on items that change the look', () => {
		expect(tryOn('hanfu')).toEqual({ outfit: 'hanfu' });
		expect(tryOn('desk-tiger')).toEqual({ desk: 'tiger' });
		expect(tryOn('ink-plum')).toEqual({});
	});

	it('sorts the shop into shelves, cheapest first', () => {
		const items = ['room-fireflies', 'hanfu', 'desk-tiger', 'wall-kite', 'ink-plum', 'rain'].map((id, i) => ({ id, price: 50 - i }));
		expect(shelves(items).map((shelf) => [shelf.name, ...shelf.items.map((item) => item.id)])).toEqual([
			['Outfits', 'rain', 'hanfu'], ['Desk', 'desk-tiger'], ['Wall', 'wall-kite'], ['Ink', 'ink-plum'], ['Window', 'room-fireflies']
		]);
	});
});
