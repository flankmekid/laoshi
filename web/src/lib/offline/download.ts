import { audioPlayer, speechUrl } from '../audio.svelte';
import { fetchAudioBlob } from '../api';
import { hanziIn, loadCharacter } from '../ink/strokes';
import { spokenIn } from '../lesson';
import { QUEUE } from '../review';
import type { LessonCard, ReadingCard } from '../types';
import { sync } from './sync.svelte';

export interface DownloadState {
	done: number;
	total: number;
	/** Recordings that could not be made, for example because voice is not set up. */
	silent: number;
}

/**
 * Save the review queue, every lesson and every reading with their strokes and sound.
 * Recordings are only fetched when asked for, because making new ones can cost money.
 */
export async function downloadAll(
	withAudio: boolean,
	report: (state: DownloadState) => void
): Promise<DownloadState> {
	const { data: path } = await sync.read<{ lessons: LessonCard[] }>('/api/lessons');
	const { data: shelf } = await sync.read<{ readings: ReadingCard[] }>('/api/readings');
	const pages = [
		QUEUE,
		'/api/notebook',
		...path.lessons.map((lesson) => `/api/lessons/${lesson.id}`),
		...shelf.readings.map((reading) => `/api/readings/${reading.id}`)
	];
	const items: unknown[] = [];
	const state: DownloadState = { done: 0, total: pages.length, silent: 0 };
	const tick = () => {
		state.done += 1;
		report({ ...state });
	};
	for (const page of pages) {
		items.push((await sync.read<unknown>(page)).data);
		tick();
	}

	const texts = spokenIn(items);
	const characters = new Set(hanziIn(texts.join('')));
	state.total += characters.size + (withAudio ? texts.length : 0);
	// The service worker keeps the stroke files it sees.
	for (const character of characters) {
		await loadCharacter(character);
		tick();
	}
	if (!withAudio) return state;
	for (const text of texts) {
		try {
			const url = await speechUrl(text);
			if (!(await sync.savedAudio(url))) await sync.saveAudio(url, await fetchAudioBlob(url));
		} catch {
			state.silent += 1;
		}
		tick();
	}
	return state;
}
