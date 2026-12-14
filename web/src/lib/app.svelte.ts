import { api } from './api';
import type { Me } from './types';

class AppState {
	me = $state<Me | null>(null);
	loading = $state(false);
	error = $state<string | null>(null);
	private inflight: Promise<void> | null = null;

	async load(): Promise<void> {
		if (this.inflight) return this.inflight;
		this.inflight = (async () => {
			this.loading = true;
			this.error = null;
			try {
				this.me = await api<Me>('/api/me');
			} catch (error) {
				this.error = error instanceof Error ? error.message : 'Could not load your profile.';
			} finally {
				this.loading = false;
			}
		})();
		try {
			await this.inflight;
		} finally {
			this.inflight = null;
		}
	}

	clear(): void {
		this.me = null;
		this.error = null;
	}
}

export const appState = new AppState();
