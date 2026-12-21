/// <reference types="@sveltejs/kit" />
/// <reference lib="webworker" />
// Caches the app itself and its public artwork. Private data never enters these caches:
// it lives in one IndexedDB per account and is erased on sign-out.
import { build, version } from '$service-worker';

const worker = self as unknown as ServiceWorkerGlobalScope;
const APP = `laoshi-app-${version}`;
const ART = 'laoshi-art-v6';
const SHELL = '/';
const ART_PATHS = ['/world/', '/yue/', '/avatar/', '/ink/', '/icons/'];

worker.addEventListener('install', (event) => {
	event.waitUntil(
		caches.open(APP).then((cache) => cache.addAll([...build, SHELL, '/manifest.webmanifest']))
	);
});

worker.addEventListener('activate', (event) => {
	event.waitUntil(
		(async () => {
			for (const name of await caches.keys()) {
				if (name !== APP && name !== ART) await caches.delete(name);
			}
			await worker.clients.claim();
		})()
	);
});

async function firstCached(name: string, request: Request): Promise<Response> {
	const cache = await caches.open(name);
	const saved = await cache.match(request);
	if (saved) return saved;
	const response = await fetch(request);
	// Exhausted artwork storage must not break a successful network response.
	if (response.ok) await cache.put(request, response.clone()).catch(() => undefined);
	return response;
}

worker.addEventListener('fetch', (event) => {
	const { request } = event;
	const url = new URL(request.url);
	if (request.method !== 'GET' || url.origin !== worker.location.origin) return;
	if (url.pathname.startsWith('/api/')) return;
	if (request.mode === 'navigate') {
		event.respondWith(
			fetch(request).catch(async () => (await caches.match(SHELL)) ?? Response.error())
		);
	} else if (build.includes(url.pathname)) {
		event.respondWith(firstCached(APP, request));
	} else if (ART_PATHS.some((path) => url.pathname.startsWith(path))) {
		event.respondWith(firstCached(ART, request));
	}
});
