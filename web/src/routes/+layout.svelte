<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/auth.svelte';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { music } from '$lib/music.svelte';
	import { initTheme, setThemePreference } from '$lib/theme';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import AppHeader from '$lib/components/AppHeader.svelte';
	import Nav from '$lib/components/Nav.svelte';
	import WordSheet from '$lib/components/WordSheet.svelte';

	let { children } = $props();

	// Focused tasks use the whole screen and bring their own way out.
	const FOCUSED = [
		/^\/chat\/session\//,
		/^\/study\/test\//,
		/^\/learn\/./,
		/^\/(onboarding|revise|warmup|voice|dev)(\/|$)/
	];
	/** The account whose device storage is ready. Pages read it as soon as they mount. */
	let opened = $state<string | null>(null);
	let path = $derived(page.url.pathname);
	let isLogin = $derived(path === '/login');
	let focused = $derived(FOCUSED.some((pattern) => pattern.test(path)));
	let onboardingRedirect = $derived(
		Boolean(
			auth.session &&
				appState.me &&
				!appState.me.settings.onboarding_completed &&
				path !== '/onboarding'
		)
	);

	onMount(() => {
		audioPlayer.restoreEffects();
		music.restore();
		initTheme();
		void auth.init();
		const resend = () => void sync.flush();
		window.addEventListener('online', resend);
		if ('serviceWorker' in navigator && import.meta.env.PROD) {
			navigator.serviceWorker.register('/service-worker.js').catch(() => {
				// The app works without offline caching.
			});
		}
		return () => window.removeEventListener('online', resend);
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
			const id = auth.session.user.id;
			// Without device storage the app still works online.
			void sync
				.open(id)
				.catch(() => {})
				.then(() => (opened = id));
			if (!appState.me && !appState.loading && !appState.error) void appState.load();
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
{:else if !auth.ready || !auth.session || opened !== auth.session.user.id}
	<div class="boot">
		<div class="boot-mark cjk-display" aria-hidden="true">老师</div>
		<p class="boot-name">laoshi</p>
		<div class="spinner" aria-hidden="true"></div>
		<p class="boot-text">{auth.ready && !auth.session ? 'Taking you to sign in…' : 'Opening your study room…'}</p>
	</div>
{:else if onboardingRedirect}
	<div class="boot">
		<div class="boot-mark cjk-display" aria-hidden="true">老师</div>
		<p class="boot-name">laoshi</p>
		<div class="spinner" aria-hidden="true"></div>
		<p class="boot-text">Setting up your study room…</p>
	</div>
{:else}
	<div class="app-shell" class:focused class:writing={path === '/ink'} class:screen={['/', '/voice', '/apartment'].includes(path)}>
		{#if !focused}<div class="chrome"><AppHeader /></div>{/if}
		{#if sync.conflicts > 0}
			<p class="notice conflict" role="status">
				{sync.conflicts === 1 ? 'One answer was' : `${sync.conflicts} answers were`} not counted,
				because another device had already graded that card.
				<button class="btn btn-quiet btn-sm" type="button" onclick={() => (sync.conflicts = 0)}>
					OK
				</button>
			</p>
		{/if}
		{@render children()}
		{#if !focused}<div class="chrome"><Nav /></div>{/if}
	</div>
	<WordSheet />
{/if}

<style>
	.app-shell {
		min-height: 100dvh;
		display: flex;
		flex-direction: column;
	}

	.app-shell:not(.focused) {
		padding: 0 0 var(--dock) var(--rail);
	}

	/** Pages that are one picture are exactly one screen high. */
	.app-shell.screen:not(.focused) {
		padding-bottom: 0;
		--scene-dock: var(--dock);
	}

	.screen {
		/* Holds the room, which is wider than the window, so that it gets cut off here. */
		position: relative;
		height: 100dvh;
		overflow: clip;
	}

	/* The writing square needs the height on small screens. Ink has its own way back. */
	@media (max-width: 999px) {
		.app-shell:not(.focused, .writing) > :global(.page) {
			/* The app header has already cleared the notch. */
			padding-block: 14px 12px;
		}

		.writing {
			--dock: 0px;
		}

		.writing .chrome {
			display: none;
		}
	}

	.conflict {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		margin: 12px var(--gutter) 0;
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
