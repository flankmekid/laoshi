import { env } from '$env/dynamic/private';
import type { RequestHandler } from './$types';

const FORWARD_HEADERS = [
	'authorization',
	'content-type',
	'accept',
	'range',
	'if-none-match',
	'if-modified-since'
];

const RESPONSE_HEADERS = [
	'content-type',
	'cache-control',
	'content-disposition',
	'content-range',
	'accept-ranges'
];

const proxy: RequestHandler = async ({ request, params }) => {
	const path = params.path ?? '';
	if (!path || path.split('/').some((part) => part === '..')) {
		return new Response(JSON.stringify({ detail: 'Bad API path.' }), {
			status: 400,
			headers: { 'content-type': 'application/json' }
		});
	}

	const base = (env.API_INTERNAL_URL || 'http://localhost:8000').replace(/\/+$/, '');
	const incoming = new URL(request.url);
	const target = `${base}/api/${path}${incoming.search}`;

	const headers = new Headers();
	for (const name of FORWARD_HEADERS) {
		const value = request.headers.get(name);
		if (value) headers.set(name, value);
	}

	const method = request.method;
	let body: ArrayBuffer | undefined;
	if (method !== 'GET' && method !== 'HEAD') {
		body = await request.arrayBuffer();
	}

	let upstream: Response;
	try {
		upstream = await fetch(target, {
			method,
			headers,
			body,
			redirect: 'manual'
		});
	} catch {
		return new Response(
			JSON.stringify({ detail: 'The laoshi API is unreachable right now.' }),
			{
				status: 502,
				headers: { 'content-type': 'application/json' }
			}
		);
	}

	const responseHeaders = new Headers();
	for (const name of RESPONSE_HEADERS) {
		const value = upstream.headers.get(name);
		if (value) responseHeaders.set(name, value);
	}
	return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
};

export const GET: RequestHandler = proxy;
export const POST: RequestHandler = proxy;
export const PUT: RequestHandler = proxy;
export const PATCH: RequestHandler = proxy;
export const DELETE: RequestHandler = proxy;
export const HEAD: RequestHandler = proxy;
export const OPTIONS: RequestHandler = proxy;
