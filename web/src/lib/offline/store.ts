/** Private data kept on this device, in one database per account. */

import type { SyncEvent } from './events';

const VERSION = 1;
type StoreName = 'cache' | 'outbox' | 'audio';

function done<T>(request: IDBRequest<T>): Promise<T> {
	return new Promise((resolve, reject) => {
		request.onsuccess = () => resolve(request.result);
		request.onerror = () => reject(request.error);
	});
}

const databaseName = (userId: string): string => `laoshi-${userId}`;

export class DeviceStore {
	private constructor(
		private database: IDBDatabase,
		readonly userId: string
	) {}

	static async open(userId: string): Promise<DeviceStore> {
		const request = indexedDB.open(databaseName(userId), VERSION);
		request.onupgradeneeded = () => {
			request.result.createObjectStore('cache');
			request.result.createObjectStore('audio');
			// Insertion order is replay order.
			request.result.createObjectStore('outbox', { autoIncrement: true });
		};
		const database = await done(request);
		// Signing out in another tab deletes the database. Do not block that.
		database.onversionchange = () => database.close();
		return new DeviceStore(database, userId);
	}

	static async erase(userId: string): Promise<void> {
		await done(indexedDB.deleteDatabase(databaseName(userId)));
	}

	close(): void {
		this.database.close();
	}

	private store(name: StoreName, mode: IDBTransactionMode): IDBObjectStore {
		return this.database.transaction(name, mode).objectStore(name);
	}

	async get<T>(name: 'cache' | 'audio', key: string): Promise<T | undefined> {
		return done(this.store(name, 'readonly').get(key));
	}

	async put(name: 'cache' | 'audio', key: string, value: unknown): Promise<void> {
		await done(this.store(name, 'readwrite').put(value, key));
	}

	async enqueue(event: SyncEvent): Promise<void> {
		// Svelte proxies cannot be stored, and the event is plain JSON anyway.
		await done(this.store('outbox', 'readwrite').add(JSON.parse(JSON.stringify(event))));
	}

	async queued(limit: number): Promise<{ key: IDBValidKey; event: SyncEvent }[]> {
		const store = this.store('outbox', 'readonly');
		const [keys, events] = await Promise.all([
			done(store.getAllKeys(null, limit)),
			done(store.getAll(null, limit) as IDBRequest<SyncEvent[]>)
		]);
		return keys.map((key, index) => ({ key, event: events[index] }));
	}

	async remove(keys: IDBValidKey[]): Promise<void> {
		const store = this.store('outbox', 'readwrite');
		await Promise.all(keys.map((key) => done(store.delete(key))));
	}

	async queuedCount(): Promise<number> {
		return done(this.store('outbox', 'readonly').count());
	}
}
