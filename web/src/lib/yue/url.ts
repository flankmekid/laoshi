declare const __YUE_REVISION__: string;

// A new URL also misses older workers' cache-first entries and the HTTP cache.
export const yueUrl = (path: string) => `${path}?v=${__YUE_REVISION__}`;
