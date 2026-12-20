import { describe, expect, it } from 'vitest';
import { DEFAULT_INK, inkColor } from './brush';
import { available, inkKey, readInk, toggleInk } from './cosmetics';

describe('shop equipment', () => {
	it('checks ownership and separates previews from purchases', () => {
		const items = [{ id: 'ink-plum', title: 'Plum', description: '', owned: false, price: 45 }];
		expect(available({ items, preview: false, coins: 300 })).toEqual([]);
		expect(available({ items, preview: true, coins: 0 })).toEqual(['ink-plum']);
		expect(toggleInk(DEFAULT_INK, 'ink-plum', [])).toEqual(DEFAULT_INK);
	});

	it('switches one slot at a time and restores only the right account', () => {
		const owned = ['ink-amber', 'paper-peach', 'seal-spring', 'ink-indigo'];
		const ink = owned.reduce((state, id) => toggleInk(state, id, owned), DEFAULT_INK);
		expect(ink).toMatchObject({ color: 'indigo', paper: 'peach', seal: 'spring' });
		expect(toggleInk(ink, 'ink-indigo', owned)).toMatchObject({ color: 'ink', paper: 'peach' });
		const storage = { getItem: (key: string) => key === inkKey('A') ? JSON.stringify(ink) : null };
		expect(readInk(storage, 'A', owned)).toEqual(ink);
		expect(readInk(storage, 'A', [])).toMatchObject({ ...DEFAULT_INK, seal: 'none' });
		expect(readInk(storage, 'B', owned)).toMatchObject({ ...DEFAULT_INK, seal: 'none' });
	});

	it('keeps older preferences and adapts ink on dark paper', () => {
		const storage = { getItem: (key: string) => key === 'laoshi-ink' ? '{"size":0.7,"paper":"moon"}' : null };
		expect(readInk(storage, 'A', ['paper-moon', 'seal-yue']))
			.toMatchObject({ size: 0.7, paper: 'moon', seal: 'yue' });
		const ink = toggleInk(DEFAULT_INK, 'ink-amber', ['ink-amber']);
		expect(inkColor({ ...ink, paper: 'night' })).not.toBe(inkColor(ink));
	});
});
