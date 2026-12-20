import type { Voice } from './types';

/** Match by catalog language so an existing single English ID stays English. */
export function selectedVoices(id: string, catalog: Voice[]) {
	const ids = id.split('|');
	const match = (language: 'zh' | 'en') =>
		catalog.find((voice) => voice.language === language && ids.includes(voice.id))?.id ?? '';
	return { zh: match('zh'), en: match('en') };
}

export function voiceIdFor(selection: { zh: string; en: string }) {
	return [selection.zh, selection.en].filter(Boolean).join('|');
}
