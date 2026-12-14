import { auth } from './auth.svelte';

export class ApiError extends Error {
	status: number;

	constructor(status: number, message: string) {
		super(message);
		this.status = status;
	}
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

async function rawFetch(path: string, options: RequestInit): Promise<Response> {
	const headers = new Headers(options.headers ?? {});
	const token = auth.session?.access_token;
	if (token) headers.set('Authorization', `Bearer ${token}`);
	const body = options.body;
	const isForm = typeof FormData !== 'undefined' && body instanceof FormData;
	if (body && !isForm && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
	return fetch(path, { ...options, headers });
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
	let response = await rawFetch(path, options);
	if (response.status === 401) {
		const session = await auth.refresh();
		if (session) response = await rawFetch(path, options);
	}
	const type = response.headers.get('content-type') ?? '';
	const data = type.includes('application/json') ? await response.json() : await response.text();
	if (!response.ok) {
		throw new ApiError(response.status, errorMessage(data, `Request failed (${response.status}).`));
	}
	return data as T;
}

export function postJson<T>(path: string, body?: unknown): Promise<T> {
	return api<T>(path, { method: 'POST', body: body === undefined ? undefined : JSON.stringify(body) });
}

export function patchJson<T>(path: string, body: unknown): Promise<T> {
	return api<T>(path, { method: 'PATCH', body: JSON.stringify(body) });
}

export async function fetchAudioBlob(url: string): Promise<Blob> {
	let response = await rawFetch(url, {});
	if (response.status === 401) {
		const session = await auth.refresh();
		if (session) response = await rawFetch(url, {});
	}
	if (!response.ok) {
		const type = response.headers.get('content-type') ?? '';
		const data = type.includes('application/json') ? await response.json() : await response.text();
		throw new ApiError(response.status, errorMessage(data, 'Audio could not be loaded.'));
	}
	return response.blob();
}
