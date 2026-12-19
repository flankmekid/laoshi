import type { Token, UserSettings, Word } from './types';

type Script = UserSettings['script'];

export function written(
	word: Pick<Word, 'hanzi' | 'traditional'>,
	script: Script = 'simplified'
): string {
	return script === 'traditional' ? word.traditional || word.hanzi : word.hanzi;
}

export function writtenToken(token: Token, script: Script = 'simplified'): string {
	return script === 'traditional' ? token.traditional || token.text : token.text;
}

/** Pinyin above a word: on every word, only on words not known yet, or only on tap. */
export function showsPinyin(token: Token, mode: UserSettings['pinyin'] = 'all'): boolean {
	if (token.lang !== 'zh' || !token.pinyin) return false;
	return mode === 'all' || (mode === 'new' && !token.known);
}

export function tokenOf(word: Word): Token {
	return {
		text: word.hanzi,
		lang: 'zh',
		kind: 'word',
		word_id: word.id,
		traditional: word.traditional,
		pinyin: word.pinyin,
		meanings: word.meanings,
		hsk_band: word.hsk_band,
		known: word.known
	};
}
