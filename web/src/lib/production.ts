import type { Word } from './types';

type Target = Pick<Word, 'hanzi' | 'traditional' | 'pinyin' | 'pinyin_numbered'>;

// Keep the diaeresis: lü and lu are different syllables. v and u: work on ASCII keyboards.
function compact(value: string) {
	return value.toLowerCase().replace(/u:|v/g, 'ü').normalize('NFD').replace(/[\s'’\-]/g, '');
}

function plain(value: string) {
	return value.replace(/[\u0304\u0301\u030c\u0300]/g, '');
}

export function matchesProduction(input: string, word: Target): boolean {
	const answer = input.trim();
	if (!answer) return false;
	if (answer === word.hanzi || answer === word.traditional) return true;
	const typed = compact(answer);
	const reading = compact(word.pinyin || '');
	if (!typed || !reading) return false;
	if (/\d/.test(typed)) {
		if (!word.pinyin_numbered) return false;
		return typed.replace(/0/g, '5') === compact(word.pinyin_numbered).replace(/0/g, '5');
	}
	return typed === reading || typed === plain(reading);
}
