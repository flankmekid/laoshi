import { api, isOffline, postJson } from '../api';
import type { Change, SyncEvent, SyncResult } from './events';
import { DeviceStore } from './store';

const BATCH = 50;
const RETRY_MS = 30_000;

type Waiting = (result: SyncResult | null) => void;

/**
 * Every study write goes through this outbox, online or not. The server ignores an
 * event id it has seen, so sending a batch again after a lost response is safe.
 */
export class Sync {
	online = $state(true);
	/** Changes that the server has not confirmed yet. */
	pending = $state(0);
	/** Answers dropped because another device had already graded that card. */
	conflicts = $state(0);

	private store: DeviceStore | null = null;
	private opening: Promise<void> | null = null;
	private flushing: Promise<void> | null = null;
	private wanted = false;
	private waiting = new Map<string, Waiting>();
	private timer: ReturnType<typeof setTimeout> | null = null;

	constructor(
		private send: (events: SyncEvent[]) => Promise<SyncResult[]> = async (events) =>
			(await postJson<{ results: SyncResult[] }>('/api/sync', { events })).results
	) {}

	open(userId: string): Promise<void> {
		if (this.store?.userId === userId) return Promise.resolve();
		this.opening ??= (async () => {
			try {
				this.store?.close();
				this.store = null;
				this.store = await DeviceStore.open(userId);
				this.pending = await this.store.queuedCount();
				void this.flush();
			} finally {
				this.opening = null;
			}
		})();
		return this.opening;
	}

	/** Forget this account on this device. */
	async erase(): Promise<void> {
		const store = this.store;
		this.store = null;
		this.pending = 0;
		this.conflicts = 0;
		if (this.timer) clearTimeout(this.timer);
		for (const resolve of this.waiting.values()) resolve(null);
		this.waiting.clear();
		if (!store) return;
		store.close();
		await DeviceStore.erase(store.userId);
	}

	/** Save a change. Resolves with the server's answer, or null when it has to wait. */
	async record(change: Change): Promise<SyncResult | null> {
		await this.opening;
		const event: SyncEvent = {
			...change,
			event_id: crypto.randomUUID(),
			occurred_at: new Date().toISOString()
		};
		if (!this.store) throw new Error('Sign in before saving.');
		await this.store.enqueue(event);
		this.pending += 1;
		const answer = new Promise<SyncResult | null>((resolve) =>
			this.waiting.set(event.event_id, resolve)
		);
		void this.flush();
		return answer;
	}

	/** Send everything that is queued, including changes recorded while this runs. */
	flush(): Promise<void> {
		this.wanted = true;
		this.flushing ??= (async () => {
			while (this.wanted) {
				this.wanted = false;
				await this.drain();
			}
			this.flushing = null;
		})();
		return this.flushing;
	}

	private async drain(): Promise<void> {
		const store = this.store;
		if (!store) return;
		if (this.timer) clearTimeout(this.timer);
		try {
			for (;;) {
				const queued = await store.queued(BATCH);
				if (!queued.length) break;
				const results = await this.send(queued.map((item) => item.event));
				const byId = new Map(results.map((result) => [result.event_id, result]));
				const settled = queued.filter((item) => {
					const status = byId.get(item.event.event_id)?.status;
					return status !== undefined && status !== 'error';
				});
				await store.remove(settled.map((item) => item.key));
				this.online = true;
				this.pending -= settled.length;
				for (const { event } of settled) {
					const result = byId.get(event.event_id)!;
					if (result.status === 'conflict') this.conflicts += 1;
					this.waiting.get(event.event_id)?.(result);
					this.waiting.delete(event.event_id);
				}
				if (settled.length < queued.length) throw new Error('some changes were not saved');
			}
			this.pending = await store.queuedCount();
		} catch (error) {
			// The account signed out, so its store is gone.
			if (this.store !== store) return;
			if (isOffline(error)) this.online = false;
			this.timer = setTimeout(() => void this.flush(), RETRY_MS);
			// Whoever is waiting carries on. The change is safe on this device.
			for (const resolve of this.waiting.values()) resolve(null);
			this.waiting.clear();
			this.pending = await store.queuedCount();
		}
	}

	/** Read from the server, or the copy on this device when there is no connection. */
	async read<T>(path: string): Promise<{ data: T; saved: boolean }> {
		await this.opening;
		try {
			const data = await api<T>(path);
			this.online = true;
			await this.store?.put('cache', path, data);
			return { data, saved: false };
		} catch (error) {
			if (!isOffline(error)) throw error;
			this.online = false;
			const data = await this.store?.get<T>('cache', path);
			if (data === undefined) throw error;
			return { data, saved: true };
		}
	}

	async remember(key: string, value: unknown): Promise<void> {
		await this.store?.put('cache', key, value);
	}

	async recall<T>(key: string): Promise<T | undefined> {
		await this.opening;
		return this.store?.get<T>('cache', key);
	}

	async savedAudio(url: string): Promise<Blob | undefined> {
		return this.store?.get<Blob>('audio', url);
	}

	async saveAudio(url: string, blob: Blob): Promise<void> {
		await this.store?.put('audio', url, blob);
	}
}

export const sync = new Sync();
