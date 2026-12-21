<script lang="ts">
	import { audioPlayer } from '$lib/audio.svelte';
	import { page } from '$app/state';
	import { appState } from '$lib/app.svelte';
	import { label, spoken, type LabelKey } from '$lib/labels';
	import Icon from './Icon.svelte';

	const places: { href: string; key: LabelKey; icon: string; also?: string[]; wide?: boolean }[] = [
		{ href: '/revise', key: 'review', icon: 'revise' },
		{ href: '/learn', key: 'learn', icon: 'book', also: ['/study'] },
		{ href: '/', key: 'home', icon: 'home' },
		{ href: '/chat', key: 'chat', icon: 'chat', also: ['/voice'] },
		{ href: '/stories', key: 'stories', icon: 'stories' },
		{ href: '/ink', key: 'ink', icon: 'brush', wide: true }
	];

	let path = $derived(page.url.pathname);
	let immersion = $derived(appState.me?.settings.ui_immersion);

	function active(place: (typeof places)[number]): boolean {
		if (place.href === '/') return path === '/' || path === '/apartment';
		return [place.href, ...(place.also ?? [])].some(
			(href) => path === href || path.startsWith(`${href}/`)
		);
	}
</script>

<nav aria-label="Main">
	{#each places as place (place.href)}
		{@const text = label(place.key, immersion)}
		<a
			href={place.href}
			onclick={() => audioPlayer.cue('tap')}
			class:wide={place.wide}
			class:home={place.href === '/'}
			aria-label={spoken(place.key)}
			aria-current={active(place) ? 'page' : undefined}
		>
			<span class="icon"><Icon name={place.icon} size={22} /></span>
			<span class="main">{text.main}</span>
			{#if text.small}<span class="other">{text.small}</span>{/if}
		</a>
	{/each}
</nav>

<style>
	nav {
		position: fixed;
		z-index: 40;
		left: 50%;
		bottom: calc(10px + var(--safe-bottom));
		transform: translateX(-50%);
		width: min(560px, calc(100vw - 24px));
		display: grid;
		grid-template-columns: repeat(5, minmax(0, 1fr));
		align-items: end;
		padding: 6px;
		background: var(--card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
	}

	a {
		display: grid;
		justify-items: center;
		min-height: 56px;
		padding: 5px 2px 4px;
		border-radius: 16px;
		color: var(--muted);
		text-decoration: none;
		font-size: 0.75rem;
		font-weight: 700;
		line-height: 1.25;
	}

	a:hover {
		color: var(--ink);
	}

	a[aria-current] {
		color: var(--cinnabar-deep);
		background: color-mix(in srgb, var(--cinnabar) 9%, transparent);
	}

	.icon {
		display: grid;
		place-items: center;
		height: 26px;
	}

	.other {
		font-size: 0.65rem;
		font-weight: 500;
	}

	.wide {
		display: none;
	}

	/* The dock becomes a side rail, so wide screens keep their height for the page. */
	@media (min-width: 1000px) {
		nav {
			top: 0;
			bottom: 0;
			left: 0;
			transform: none;
			width: var(--rail);
			align-content: center;
			grid-template-columns: 1fr;
			gap: 6px;
			padding: 10px;
			border-width: 0 1px 0 0;
			border-radius: 0;
			box-shadow: none;
		}

		a {
			min-height: 64px;
			align-content: center;
			border-radius: var(--radius-sm);
		}

		.wide {
			display: grid;
		}

		.home {
			order: -1;
		}
	}
</style>
