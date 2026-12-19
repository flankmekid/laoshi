import { sync } from './offline/sync.svelte';
import type { Token } from './types';

export type DeckSource = 'review' | 'chat' | 'reader' | 'pdf';

interface Place {
	sentence?: string;
	sessionId?: string | null;
}

class WordPopupState {
	open = $state(false);
	token = $state<Token | null>(null);
	source = $state<DeckSource>('review');
	place = $state<Place>({});

	/** Show a word. Looking one up is evidence of exposure, never of recall. */
	show(token: Token, source: DeckSource = 'review', place: Place = {}): void {
		this.token = { ...token };
		this.source = source;
		this.place = place;
		this.open = true;
		if (source === 'review') return;
		void sync.record({
			attempt: {
				skill: 'meaning',
				source: 'lookup',
				result: 'exposure',
				assistance: 'lookup',
				word_id: token.word_id,
				hanzi: token.text.slice(0, 20),
				session_id: place.sessionId,
				context: (place.sentence ?? '').slice(0, 300)
			}
		});
	}

	close(): void {
		this.open = false;
	}
}

export const wordPopup = new WordPopupState();
