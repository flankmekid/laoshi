import { expect, it } from 'vitest';
import { matchesProduction } from './production';

const dou = { hanzi: '都', pinyin: 'dōu', pinyin_numbered: 'dou1' };

it('allows a standard keyboard and checks any explicit tone', () => {
	for (const text of ['都', 'dou', ' DOU ', 'dōu', 'dou1', 'do\u0304u'])
		expect(matchesProduction(text, dou)).toBe(true);
	for (const text of ['', 'duo', 'dǒu', 'dou4', 'dou11', 'dou!'])
		expect(matchesProduction(text, dou)).toBe(false);
});

it('accepts traditional characters and keyboard spellings for ü without conflating u', () => {
	const word = { hanzi: '绿色', traditional: '綠色', pinyin: 'lǜ sè', pinyin_numbered: 'lü4 se4' };
	for (const text of ['綠色', 'lüse', 'lvse', 'lu: se', 'lv4se4', 'lǜsè'])
		expect(matchesProduction(text, word)).toBe(true);
	expect(matchesProduction('luse', word)).toBe(false);
});
