import type { ThemePreference } from './types';

const STORAGE_KEY = 'laoshi-theme';

let current: ThemePreference | null = null;
let media: MediaQueryList | null = null;

function readStored(): ThemePreference | null {
	if (typeof document === 'undefined') return null;
	try {
		const stored = localStorage.getItem(STORAGE_KEY);
		if (stored === 'light' || stored === 'dark' || stored === 'system') return stored;
	} catch {
		// Filled below from the cookie fallback.
	}
	try {
		const match = document.cookie.match(/(?:^|; )laoshi-theme=(light|dark|system)/);
		if (match) return match[1] as ThemePreference;
	} catch {
		// No cookie access; the OS preference remains the default.
	}
	return null;
}

function writeStored(preference: ThemePreference): void {
	try {
		localStorage.setItem(STORAGE_KEY, preference);
	} catch {
		// Storage may be blocked; the profile setting still applies on load.
	}
	try {
		document.cookie = `${STORAGE_KEY}=${preference}; path=/; max-age=31536000; SameSite=Lax`;
	} catch {
		// Cookies may be blocked; no pre-paint cache is available then.
	}
}

function watchSystem(): void {
	if (media || typeof window === 'undefined' || !window.matchMedia) return;
	media = window.matchMedia('(prefers-color-scheme: dark)');
	media.addEventListener('change', () => {
		if (current === 'system') applyTheme('system');
	});
}

export function applyTheme(preference: ThemePreference): void {
	if (typeof document === 'undefined') return;
	const dark =
		preference === 'dark' ||
		(preference === 'system' &&
			typeof window !== 'undefined' &&
			!!window.matchMedia &&
			window.matchMedia('(prefers-color-scheme: dark)').matches);
	const root = document.documentElement;
	root.dataset.theme = dark ? 'dark' : 'light';
	root.style.colorScheme = dark ? 'dark' : 'light';
	document
		.querySelector('meta[name="theme-color"]')
		?.setAttribute('content', dark ? '#18140f' : '#f3eadb');
}

/** Read the cached preference on the client and start following the OS. */
export function initTheme(): void {
	if (current === null) current = readStored() ?? 'system';
	applyTheme(current);
	watchSystem();
}

/** Apply and cache a preference; the profile settings are saved separately. */
export function setThemePreference(preference: ThemePreference): void {
	current = preference;
	writeStored(preference);
	applyTheme(preference);
	watchSystem();
}
