<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/auth.svelte';
	import { appState } from '$lib/app.svelte';
	import { initTheme, setThemePreference } from '$lib/theme';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import TabBar from '$lib/components/TabBar.svelte';
	import WordSheet from '$lib/components/WordSheet.svelte';

	let { children } = $props();

	const hideTabsOn = ['/chat/session', '/study/test', '/onboarding'];
	let path = $derived(page.url.pathname);
	let isLogin = $derived(path === '/login');
	let showTabs = $derived(
		Boolean(auth.session) && !isLogin && !hideTabsOn.some((prefix) => path.startsWith(prefix))
	);
	let onboardingRedirect = $derived(
		Boolean(
			auth.session &&
				appState.me &&
				!appState.me.settings.onboarding_completed &&
				path !== '/onboarding'
		)
	);

	onMount(() => {
		initTheme();
		void auth.init();
		if ('serviceWorker' in navigator && import.meta.env.PROD) {
			navigator.serviceWorker.register('/sw.js').catch(() => {
				// The app works without offline caching.
			});
		}
	});

	$effect(() => {
		if (!auth.ready) return;
		if (!auth.session && path !== '/login') {
			void goto('/login', { replaceState: true });
		} else if (auth.session && path === '/login') {
			void goto('/', { replaceState: true });
		}
	});

	$effect(() => {
		if (!auth.ready || !auth.session) return;
		const me = appState.me;
		if (!me) return;
		if (!me.settings.onboarding_completed && path !== '/onboarding') {
			void goto('/onboarding', { replaceState: true });
		} else if (me.settings.onboarding_completed && path === '/onboarding') {
			void goto('/', { replaceState: true });
		}
	});

	$effect(() => {
		const theme = appState.me?.settings.theme;
		if (theme) setThemePreference(theme);
	});

	$effect(() => {
		if (!auth.ready) return;
		if (auth.session) {
			if (!appState.me && !appState.loading) void appState.load();
		} else {
			appState.clear();
			wordPopup.close();
		}
	});

	$effect(() => {
		// A popup belongs to the page that opened it.
		if (!isLogin) return;
		wordPopup.close();
	});
</script>

<svelte:head>
	<title>laoshi · 老师</title>
</svelte:head>

{#if isLogin}
	{@render children()}
{:else if !auth.ready || !auth.session}
	<div class="boot">
		<div class="boot-mark cjk-display" aria-hidden="true">老师</div>
		<p class="boot-name">laoshi</p>
		<div class="spinner" aria-hidden="true"></div>
		<p class="boot-text">{auth.ready ? 'Taking you to sign in…' : 'Opening your study room…'}</p>
	</div>
{:else if onboardingRedirect}
	<div class="boot">
		<div class="boot-mark cjk-display" aria-hidden="true">老师</div>
		<p class="boot-name">laoshi</p>
		<div class="spinner" aria-hidden="true"></div>
		<p class="boot-text">Setting up your study room…</p>
	</div>
{:else}
	<div class="app-shell" class:tabs-visible={showTabs}>
		{@render children()}
	</div>
	{#if showTabs}
		<TabBar />
	{/if}
	<WordSheet />
{/if}

<style>
	.app-shell {
		min-height: 100dvh;
		display: flex;
		flex-direction: column;
	}

	.app-shell.tabs-visible {
		padding-bottom: calc(92px + var(--safe-bottom));
	}

	.boot {
		min-height: 100dvh;
		display: grid;
		place-content: center;
		justify-items: center;
		gap: 8px;
		padding: 24px;
		text-align: center;
	}

	.boot-mark {
		font-size: clamp(4rem, 12vw, 7rem);
		line-height: 1;
		color: var(--cinnabar);
		opacity: 0.86;
	}

	.boot-name {
		font-family: var(--font-display);
		font-size: 1.5rem;
		font-style: italic;
	}

	.boot-text {
		font-size: var(--text-sm);
		color: var(--muted);
	}
</style>
