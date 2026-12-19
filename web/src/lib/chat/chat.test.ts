import { describe, expect, it, vi } from 'vitest';
import { ApiError } from '../api';
import type { Message } from '../types';
import { Conversation } from './conversation.svelte';
import { merge, readEvents, type ChatEvent } from './events';

const ID = '11111111-1111-4111-8111-111111111111';

const message = (id: number, role: 'user' | 'assistant', text: string, turn = 't1') =>
	({ id, role, text, tokens: [], extra: {}, turn_id: turn }) as unknown as Message;

function body(chunks: (string | Uint8Array)[], broken = false): ReadableStream<Uint8Array> {
	return new ReadableStream({
		start(controller) {
			for (const chunk of chunks) {
				controller.enqueue(typeof chunk === 'string' ? new TextEncoder().encode(chunk) : chunk);
			}
			if (broken) controller.error(new TypeError('network'));
			else controller.close();
		}
	});
}
const stream = (...events: ChatEvent[]) =>
	new Response(body(events.map((event) => `${JSON.stringify(event)}\n`)));
const json = (value: unknown, status = 200) =>
	new Response(JSON.stringify(value), {
		status,
		headers: { 'content-type': 'application/json' }
	});
const session = { session: { id: ID, kind: 'chat', title: null } };

/** Answer requests in order, and remember what was asked. */
function server(...answers: (Response | Error | (() => Response))[]) {
	const calls: { path: string; body: Record<string, unknown> | null }[] = [];
	const request = vi.fn(async (path: string, options: RequestInit = {}) => {
		calls.push({ path, body: options.body ? JSON.parse(String(options.body)) : null });
		const answer = answers.shift();
		if (!answer) throw new Error(`unexpected request: ${path}`);
		if (answer instanceof Error) throw answer;
		return typeof answer === 'function' ? answer() : answer;
	});
	return { calls, chat: new Conversation(ID, request, async () => {}) };
}

describe('reply stream', () => {
	it('reads lines that are cut inside a Chinese character', async () => {
		const bytes = new TextEncoder().encode('{"type":"title","title":"月亮"}\n{"type":"title","title":"茶"}');
		const found = [];
		for await (const event of readEvents(body([bytes.slice(0, 27), bytes.slice(27)]))) found.push(event);
		expect(found).toEqual([
			{ type: 'title', title: '月亮' },
			{ type: 'title', title: '茶' }
		]);
	});

	it('replaces a growing bubble instead of adding it again', () => {
		const before = [message(1, 'user', '你好'), message(2, 'assistant', '你')];
		const after = merge(before, [message(3, 'assistant', '好'), message(2, 'assistant', '你好')]);
		expect(after.map((m) => m.text)).toEqual(['你好', '你好', '好']);
	});
});

describe('conversation', () => {
	it('releases a queued message just once after the final bubble', async () => {
		const { chat, calls } = server(json(session), stream({ type: 'done', status: 'complete', messages: [] }));
		const first = chat.send('first');
		chat.queue();
		expect(chat.takeQueued()).toBe(false);
		await first;
		expect(calls).toHaveLength(2);
		expect(chat.takeQueued()).toBe(true);
		expect(chat.takeQueued()).toBe(false);
	});

	it('drops the queue on failure or navigation', async () => {
		const { chat } = server(json(session), json({ detail: 'Unsent' }, 400));
		const first = chat.send('first');
		chat.queue();
		await first;
		expect(chat.failure).toBeTruthy();
		expect(chat.queued).toBe(false);
		chat.busy = true;
		chat.queue();
		chat.close();
		expect(chat.queued).toBe(false);
	});

	const mine = message(1, 'user', '你好');
	const reply = [message(2, 'assistant', '你好！'), message(3, 'assistant', '吃了吗？')];

	it('creates the chat with the first message, not before', async () => {
		const { calls, chat } = server(
			json({ detail: 'session not found' }, 404),
			json(session),
			stream(
				{ type: 'user', message: mine },
				{ type: 'bubble', message: reply[0] },
				{ type: 'done', status: 'complete', messages: [mine, ...reply] },
				{ type: 'title', title: '打招呼' }
			)
		);
		await chat.load(true);
		expect(calls).toHaveLength(1);
		await chat.send('你好');
		expect(calls[1]).toEqual({ path: '/api/chats', body: { id: ID } });
		expect(chat.messages.map((m) => m.id)).toEqual([1, 2, 3]);
		expect(chat.session?.title).toBe('打招呼');
		expect(chat).toMatchObject({ busy: false, outgoing: null, failure: null });
	});

	it('repeats a turn under the same id when the connection drops', async () => {
		const { calls, chat } = server(
			json(session),
			new ApiError(0, 'You are offline.'),
			new Response(body([`${JSON.stringify({ type: 'user', message: mine })}\n`], true)),
			stream({ type: 'done', status: 'complete', messages: [mine, ...reply] })
		);
		await chat.send('你好');
		const turns = calls.filter((call) => call.path.endsWith('/turns')).map((c) => c.body?.turn_id);
		expect(turns).toHaveLength(3);
		expect(new Set(turns).size).toBe(1);
		expect(chat.messages).toHaveLength(3);
	});

	it('lets the learner retry a failed turn and keeps the question once', async () => {
		const { calls, chat } = server(
			json(session),
			stream(
				{ type: 'user', message: mine },
				{ type: 'error', code: 'reply_failed', detail: 'No reply.', status: 'failed', messages: [mine] }
			),
			stream({ type: 'done', status: 'complete', messages: [mine, ...reply] })
		);
		await chat.send('你好');
		expect(chat.failure).toMatchObject({ code: 'reply_failed', retry: true });
		await chat.again();
		expect(calls[2].body?.turn_id).toBe(calls[1].body?.turn_id);
		expect(chat.messages).toHaveLength(3);
		expect(chat.failure).toBeNull();
	});

	it('keeps the reason and turn id when reopening a failed chat', async () => {
		const { calls, chat } = server(
			json({ ...session, messages: [mine], has_more: false, last_turn: {
				id: 't1', status: 'failed', error: 'provider_limit', detail: 'Try again later.'
			} }),
			stream({ type: 'done', status: 'complete', messages: [mine, ...reply] })
		);
		await chat.load();
		expect(chat.failure).toMatchObject({ code: 'provider_limit', detail: 'Try again later.', retry: true });
		await chat.again();
		expect(calls[1].body?.turn_id).toBe('t1');
	});

	it('drops bubbles that an interrupted reply did not keep', async () => {
		vi.spyOn(crypto, 'randomUUID').mockReturnValueOnce('t1' as ReturnType<typeof crypto.randomUUID>);
		const { chat } = server(
			json(session),
			stream(
				{ type: 'bubble', message: reply[0] },
				{ type: 'bubble', message: reply[1] },
				{ type: 'error', code: 'timeout', detail: 'Too long.', status: 'interrupted', messages: [mine, reply[0]] }
			)
		);
		await chat.send('你好');
		expect(chat.messages.map((m) => m.id)).toEqual([1, 2]);
		expect(chat.failure).toMatchObject({ retry: false });
	});

	it('waits for a reply that another server process is writing', async () => {
		const { calls, chat } = server(
			json({ ...session, messages: [mine], has_more: false, last_turn: { id: 't1', status: 'streaming' } }),
			stream({ type: 'pending', retry_ms: 3000, messages: [mine] }),
			stream({ type: 'done', status: 'complete', messages: [mine, ...reply] })
		);
		await chat.load();
		await vi.waitFor(() => expect(chat.busy).toBe(false));
		expect(calls.slice(1).map((call) => call.path)).toEqual(['/api/turns/t1', '/api/turns/t1']);
		expect(chat.messages).toHaveLength(3);
	});

	it('does not repeat a message that the server refused', async () => {
		const { calls, chat } = server(
			json(session),
			json({ detail: 'Enough for today.', code: 'daily_budget' }, 429)
		);
		await chat.send('你好');
		expect(calls).toHaveLength(2);
		expect(chat.failure).toEqual({ code: 'daily_budget', detail: 'Enough for today.', retry: true });
		expect(chat.outgoing?.text).toBe('你好');
	});
});
