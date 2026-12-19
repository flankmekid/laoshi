import { ApiError, checked, isOffline, request as authorized } from '../api';
import { avatarState } from '../avatar.svelte';
import type { Message, SessionInfo } from '../types';
import { merge, readEvents, type ChatEvent } from './events';

interface Turn {
	id: string;
	text: string;
	imageIds: string[];
}
interface Failure {
	code: string | null;
	detail: string;
	/** Sending the same turn again is safe and has a point. */
	retry: boolean;
}
interface Page {
	session: SessionInfo;
	messages: Message[];
	has_more: boolean;
	last_turn: { id: string; status: string; error?: string | null; detail?: string | null } | null;
}

const RECONNECTS = 5;

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const json = (body: unknown): RequestInit => ({ method: 'POST', body: JSON.stringify(body) });

/**
 * One open chat. The server owns every reply: this class shows it, follows it again after
 * a lost connection, and repeats a turn only under its own id, so nothing is sent twice.
 */
export class Conversation {
	session = $state.raw<SessionInfo | null>(null);
	messages = $state.raw<Message[]>([]);
	hasMore = $state(false);
	loading = $state(false);
	/** The learner's words before the server has stored them. */
	outgoing = $state.raw<Turn | null>(null);
	/** A reply is on its way. Nothing can be sent until its last bubble. */
	busy = $state(false);
	queued = $state(false);
	searching = $state(false);
	failure = $state<Failure | null>(null);
	/** The last reply that finished here, for reading it aloud. */
	replied = $state.raw<Message[]>([]);

	private closed = false;
	private last: Turn | null = null;

	constructor(
		readonly id: string,
		private request: typeof authorized = authorized,
		private pause: (ms: number) => Promise<unknown> = wait
	) {}

	close(): void {
		this.closed = true;
		this.queued = false;
	}

	// Keep the queued text and pictures in the locked composer until dispatch.
	queue(): void {
		if (!this.closed && this.busy) this.queued = true;
	}

	takeQueued(): boolean {
		if (this.busy || !this.queued) return false;
		this.queued = false;
		return !this.closed && !this.failure && !this.session?.ended_at;
	}

	private async get<T>(path: string, options?: RequestInit): Promise<T> {
		return (await checked(await this.request(path, options))).json() as Promise<T>;
	}

	/** Load the newest messages. `fresh` allows a chat that does not exist yet. */
	async load(fresh = false): Promise<void> {
		this.loading = true;
		try {
			const page = await this.get<Page>(`/api/sessions/${this.id}`);
			this.session = page.session;
			this.messages = merge(this.messages, page.messages);
			this.hasMore = page.has_more;
			if (page.session.unread) {
				void this.request(`/api/sessions/${this.id}/read`, { method: 'POST' }).catch(() => {});
			}
			if (page.last_turn?.status === 'streaming') void this.follow(page.last_turn.id);
			else if (page.last_turn?.status === 'failed') this.offerAgain(page.last_turn);
		} catch (error) {
			if (!(fresh && error instanceof ApiError && error.status === 404)) throw error;
		} finally {
			this.loading = false;
		}
	}

	async earlier(): Promise<void> {
		const first = this.messages[0]?.id;
		if (!first) return;
		const page = await this.get<Page>(`/api/sessions/${this.id}?before=${first}`);
		this.messages = merge(this.messages, page.messages);
		this.hasMore = page.has_more;
	}

	async send(text: string, imageIds: string[] = []): Promise<void> {
		if (this.busy) return;
		await this.deliver({ id: crypto.randomUUID(), text, imageIds });
	}

	/** Run the failed turn again under the same id. */
	async again(): Promise<void> {
		if (this.last && !this.busy) await this.deliver(this.last);
	}

	/** Give back a message that the server did not take, so it can be changed. */
	takeBack(): string {
		const text = this.outgoing?.text ?? '';
		this.outgoing = null;
		return text;
	}

	/** Follow a reply that the server already started. */
	async follow(turnId: string): Promise<void> {
		if (this.busy) return;
		this.busy = true;
		this.failure = null;
		await this.run(() => this.request(`/api/turns/${turnId}`), turnId);
	}

	private offerAgain(turn: NonNullable<Page['last_turn']>): void {
		const turnId = turn.id;
		const mine = this.messages.find((m) => m.turn_id === turnId && m.role === 'user');
		if (!mine) return;
		const imageIds = (mine.images ?? []).map((image) => image.url.split('/').pop()!);
		this.last = { id: turnId, text: mine.text, imageIds };
		this.failure = { code: turn.error ?? null, detail: turn.detail ?? 'The reply did not arrive.', retry: true };
	}

	private async deliver(turn: Turn): Promise<void> {
		this.busy = true;
		this.failure = null;
		this.last = turn;
		const stored = this.messages.some((m) => m.turn_id === turn.id && m.role === 'user');
		if (!stored) this.outgoing = turn;
		await this.run(async () => {
			if (!this.session) {
				const made = await this.get<{ session: SessionInfo }>('/api/chats', json({ id: this.id }));
				this.session = made.session;
			}
			const body = { turn_id: turn.id, text: turn.text, image_ids: turn.imageIds };
			return this.request(`/api/sessions/${this.id}/turns`, json(body));
		}, turn.id);
	}

	private async run(open: () => Promise<Response>, turnId: string): Promise<void> {
		avatarState.set('thinking', 60_000);
		let tries = 0;
		let ended = false;
		try {
			while (!this.closed) {
				try {
					const response = await checked(await open());
					for await (const event of readEvents(response.body!)) {
						if (this.closed) return;
						if (this.apply(event, turnId)) {
							// The title can still follow, but the learner may write again now.
							ended = true;
							this.busy = this.searching = false;
						}
						tries = 0;
						if (event.type === 'pending') await this.pause(event.retry_ms);
					}
					if (ended) return;
					// The stream ended early, or the turn runs elsewhere. Ask for it again.
				} catch (error) {
					if (ended) return;
					const lost = isOffline(error) || !(error instanceof ApiError);
					if (!lost || tries >= RECONNECTS) {
						this.fail(error);
						return;
					}
				}
				tries += 1;
				if (tries > RECONNECTS) return this.fail(null);
				await this.pause(Math.min(8000, 500 * 2 ** tries));
			}
		} finally {
			if (!ended) this.busy = this.searching = false;
			if (this.failure) this.queued = false;
		}
	}

	private fail(error: unknown): void {
		avatarState.set('neutral');
		const known = error instanceof ApiError;
		this.failure = {
			code: known ? error.code : null,
			detail: known ? error.message : 'The connection was lost.',
			retry: !known || isOffline(error) || error.status >= 500 || error.code === 'daily_budget'
		};
	}

	/** Returns true after the last event of a turn. */
	private apply(event: ChatEvent, turnId: string): boolean {
		if ('message' in event) {
			this.searching = false;
			this.messages = merge(this.messages, [event.message]);
			if (event.type === 'user') this.outgoing = null;
			return false;
		}
		if (event.type === 'status') {
			this.searching = true;
			return false;
		}
		if (event.type === 'title') {
			if (this.session) this.session = { ...this.session, title: event.title };
			return false;
		}
		this.messages = merge(this.messages, event.messages);
		if (event.messages.some((message) => message.role === 'user')) this.outgoing = null;
		if (event.type === 'pending') return false;

		// Bubbles that were shown but did not survive an interrupted reply are dropped.
		const kept = new Set(event.messages.map((message) => message.id));
		this.messages = this.messages.filter((m) => m.turn_id !== turnId || kept.has(m.id));
		const reply = event.messages.filter((message) => message.role === 'assistant');
		avatarState.set(reply.at(-1)?.expression ?? 'neutral', 9000);
		if (event.type === 'error') {
			this.failure = {
				code: event.code,
				detail: event.detail,
				retry: event.status === 'failed' && this.last?.id === turnId
			};
		} else {
			this.replied = reply;
		}
		return true;
	}
}
