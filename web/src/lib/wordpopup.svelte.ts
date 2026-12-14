import type { Token } from './types';

export type DeckSource = 'review' | 'chat' | 'reader' | 'pdf';

class WordPopupState {
	open = $state(false);
	token = $state<Token | null>(null);
	source = $state<DeckSource>('review');

	show(token: Token, source: DeckSource = 'review'): void {
		this.token = { ...token };
		this.source = source;
		this.open = true;
	}

	close(): void {
		this.open = false;
	}
}

export const wordPopup = new WordPopupState();
