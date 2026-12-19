import type { Message } from '../types';

/** One line of a reply stream. */
export type ChatEvent =
	| { type: 'user' | 'bubble'; message: Message }
	| { type: 'status'; status: 'searching' }
	| { type: 'title'; title: string }
	/** Another server process is writing this reply. Ask again after a while. */
	| { type: 'pending'; retry_ms: number; messages: Message[] }
	| { type: 'done'; status: string; messages: Message[] }
	| { type: 'error'; code: string; detail: string; status: string; messages: Message[] };

/** Read newline-delimited JSON, whatever way the network cuts it into pieces. */
export async function* readEvents(body: ReadableStream<Uint8Array>): AsyncGenerator<ChatEvent> {
	const reader = body.getReader();
	const decoder = new TextDecoder();
	let rest = '';
	try {
		for (;;) {
			const { done, value } = await reader.read();
			rest += decoder.decode(value, { stream: !done });
			const lines = rest.split('\n');
			rest = lines.pop()!;
			for (const line of lines) if (line.trim()) yield JSON.parse(line) as ChatEvent;
			if (done) break;
		}
		if (rest.trim()) yield JSON.parse(rest) as ChatEvent;
	} finally {
		void reader.cancel().catch(() => {});
	}
}

/** Add or replace messages by id. Ids grow with time, so they also give the order. */
export function merge(messages: Message[], incoming: Message[]): Message[] {
	const byId = new Map(messages.map((message) => [message.id, message]));
	for (const message of incoming) byId.set(message.id, message);
	return [...byId.values()].sort((a, b) => a.id - b.id);
}
