import 'fake-indexeddb/auto';
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../auth.svelte', () => ({ auth: { session: null, refresh: async () => null } }));

import { ApiError } from '../api';
import type { SyncEvent, SyncResult } from './events';
import { Sync } from './sync.svelte';

const review = (id: number) => ({ review: { user_word_id: id, rating: 3, version: 0 } });
const offline = () => Promise.reject(new ApiError(0, 'You are offline.'));
const accept = async (events: SyncEvent[]): Promise<SyncResult[]> =>
	events.map((event) => ({ event_id: event.event_id, status: 'applied' }));

let user = 0;
beforeEach(() => {
	user += 1;
});

describe('outbox', () => {
	it('keeps changes through a reload and sends them in order', async () => {
		const first = new Sync(offline);
		await first.open(`u${user}`);
		expect(await first.record(review(1))).toBeNull();
		expect(await first.record(review(2))).toBeNull();
		expect(first.online).toBe(false);

		const sent: number[] = [];
		const second = new Sync(async (events) => {
			for (const event of events) if ('review' in event) sent.push(event.review.user_word_id);
			return accept(events);
		});
		await second.open(`u${user}`);
		await second.flush();
		expect(sent).toEqual([1, 2]);
		expect(second.pending).toBe(0);
	});

	it('repeats the same event id when a response is lost', async () => {
		const ids: string[] = [];
		let lost = true;
		const sync = new Sync(async (events) => {
			ids.push(events[0].event_id);
			if (lost) return offline();
			return [{ event_id: events[0].event_id, status: 'duplicate' }];
		});
		await sync.open(`u${user}`);
		await sync.record(review(1));
		lost = false;
		await sync.flush();
		expect(new Set(ids).size).toBe(1);
		expect(sync.pending).toBe(0);
	});

	it('drops conflicts and bad events but keeps failed ones', async () => {
		const answers: SyncResult['status'][] = ['conflict', 'rejected', 'error'];
		const queue = new Sync(offline);
		await queue.open(`u${user}`);
		for (const id of [1, 2, 3]) await queue.record(review(id));
		const sync = new Sync(async (events) =>
			events.map((event, index) => ({
				event_id: event.event_id,
				status: events.length === 3 ? answers[index] : 'error'
			}))
		);
		await sync.open(`u${user}`);
		await sync.flush();
		expect(sync.conflicts).toBe(1);
		expect(sync.pending).toBe(1);
	});

	it('gives each caller the answer for its own change', async () => {
		const sync = new Sync(accept);
		await sync.open(`u${user}`);
		const answers = await Promise.all([1, 2, 3].map((id) => sync.record(review(id))));
		expect(answers.map((answer) => answer?.status)).toEqual(['applied', 'applied', 'applied']);
		expect(sync.pending).toBe(0);
	});

	it('leaves nothing behind after signing out', async () => {
		const sync = new Sync(offline);
		await sync.open(`u${user}`);
		await sync.record(review(1));
		await sync.remember('private', 'secret');
		await sync.erase();
		await sync.open(`u${user}`);
		expect(sync.pending).toBe(0);
		expect(await sync.recall('private')).toBeUndefined();
		await expect(new Sync(accept).record(review(1))).rejects.toThrow('Sign in');
	});

	it('never mixes two accounts', async () => {
		const sync = new Sync(offline);
		await sync.open(`a${user}`);
		await sync.remember('private', 'mine');
		await sync.open(`b${user}`);
		expect(await sync.recall('private')).toBeUndefined();
	});
});
