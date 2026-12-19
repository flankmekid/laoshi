import { auth } from './auth.svelte';

export class ApiError extends Error {
	constructor(
		readonly status: number,
		message: string,
		readonly code: string | null = null
	) {
		super(message);
	}
}

/** The request never reached the API: no network, or the web server cannot see it. */
export function isOffline(error: unknown): boolean {
	return error instanceof ApiError && (error.status === 0 || error.status === 502);
}

function errorMessage(data: unknown, fallback: string): string {
	if (data && typeof data === 'object') {
		const payload = data as { detail?: unknown; error?: unknown };
		const detail = payload.detail ?? payload.error;
		if (typeof detail === 'string') return detail;
		if (Array.isArray(detail)) {
			const parts = detail
				.map((item) => {
					if (item && typeof item === 'object' && 'msg' in item) return String(item.msg);
					return String(item);
				})
				.filter(Boolean);
			if (parts.length) return parts.join('. ');
		}
	}
	if (typeof data === 'string' && data.length < 300) return data;
	return fallback;
}

/** Fetch with the session token, and once more after refreshing an expired one. */
export async function request(path: string, options: RequestInit = {}): Promise<Response> {
	const response = await rawFetch(path, options);
	if (response.status !== 401) return response;
	return (await auth.refresh()) ? rawFetch(path, options) : response;
}

async function failure(response: Response, fallback: string): Promise<ApiError> {
	const type = response.headers.get('content-type') ?? '';
	const data = type.includes('application/json') ? await response.json() : await response.text();
	const code = data && typeof data === 'object' && 'code' in data ? String(data.code) : null;
	return new ApiError(response.status, errorMessage(data, fallback), code);
}

/** Throw the API's own message unless the response is good. */
export async function checked(response: Response, fallback?: string): Promise<Response> {
	if (response.ok) return response;
	throw await failure(response, fallback ?? `Request failed (${response.status}).`);
}

async function rawFetch(path: string, options: RequestInit): Promise<Response> {
	const headers = new Headers(options.headers ?? {});
	const token = auth.session?.access_token;
	if (token) headers.set('Authorization', `Bearer ${token}`);
	const body = options.body;
	const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
	if (body && !isForm && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
	try {
		return await fetch(path, { ...options, headers });
	} catch (error) {
		if (options.signal?.aborted) throw error;
		throw new ApiError(0, 'You are offline.');
	}
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
	const response = await checked(await request(path, options));
	if (response.status === 204) return undefined as T;
	const type = response.headers.get('content-type') ?? '';
	return (type.includes('application/json') ? response.json() : response.text()) as Promise<T>;
}

export function postJson<T>(path: string, body?: unknown): Promise<T> {
	return api<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) });
}

export function patchJson<T>(path: string, body: unknown): Promise<T> {
	return api<T>(path, { method: 'PATCH', body: JSON.stringify(body) });
}

export async function fetchAudioBlob(url: string): Promise<Blob> {
	const response = await checked(await request(url), 'Audio could not be loaded.');
	return response.blob();
}
