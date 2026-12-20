<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import { profileIconId } from '$lib/profileIcons';
	import Icon from './Icon.svelte';
	import ProfileFace from './ProfileFace.svelte';
	import SignOut from './SignOut.svelte';

	let details = $state<HTMLDetailsElement | null>(null);

	let user = $derived(appState.me?.user);
	let displayName = $derived(user?.display_name || user?.email?.split('@')[0] || 'You');
	let icon = $derived(profileIconId(user?.avatar_url));

	function close() {
		if (details) details.open = false;
	}

	function dismiss(event: Event) {
		if (details?.open && !event.composedPath().includes(details)) close();
	}

	function escape(event: KeyboardEvent) {
		if (event.key !== 'Escape' || !details?.open) return;
		close();
		details.querySelector('summary')?.focus();
	}
</script>

<svelte:window onpointerdown={dismiss} onfocusin={dismiss} onkeydown={escape} />

<details class="user-menu" bind:this={details}>
	<summary class="trigger" aria-label="Your profile menu">
		<ProfileFace {icon} frame={appState.me?.settings.frame} />
		<span class="name">{displayName}</span>
		<Icon name="chevron-right" size={15} />
	</summary>
	<div class="menu" role="menu">
		<p class="signed">Signed in as<br /><strong>{user?.email ?? 'owner'}</strong></p>
		<hr class="rule" />
		<a role="menuitem" href="/progress" onclick={close}>
			<Icon name="star" size={18} /> Progress
		</a>
		<a role="menuitem" href="/memories" onclick={close}>
			<Icon name="eye" size={18} /> What {appState.me?.character.name ?? 'Yue'} remembers
		</a>
		<a role="menuitem" href="/customize" onclick={close}>
			<Icon name="sliders" size={18} /> Customize
		</a>
		<a role="menuitem" href="/customize#account" onclick={close}>
			<Icon name="clock" size={18} /> Account
		</a>
		<SignOut role="menuitem"><Icon name="arrow-left" size={18} /> Sign out</SignOut>
	</div>
</details>

<style>
	.user-menu {
		position: relative;
	}

	.trigger {
		display: inline-flex;
		align-items: center;
		gap: 8px;
		min-height: 46px;
		padding: 4px 10px 4px 4px;
		border-radius: 999px;
		border: 1px solid var(--line);
		background: color-mix(in srgb, var(--card) 70%, transparent);
		cursor: pointer;
		list-style: none;
		font-weight: 700;
		font-size: var(--text-sm);
	}

	.trigger::-webkit-details-marker {
		display: none;
	}

	.trigger:hover {
		background: var(--card-bright);
	}

	.trigger > :global(svg) {
		transform: rotate(90deg);
		transition: transform 180ms ease-out;
		color: var(--muted);
	}

	details[open] .trigger > :global(svg) {
		transform: rotate(270deg);
	}

	@media (prefers-reduced-motion: no-preference) {
		details[open] .menu {
			transform-origin: 24px top;
			animation: unfold 190ms cubic-bezier(0.2, 0.75, 0.25, 1);
		}
	}

	@keyframes unfold {
		from {
			opacity: 0;
			transform: translateY(-5px) scale(0.975);
		}
	}

	details[open] .trigger {
		background: var(--card-bright);
		border-color: var(--line-strong);
	}

	.name {
		max-width: 120px;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.menu {
		position: absolute;
		z-index: 50;
		top: calc(100% + 8px);
		left: 0;
		width: min(268px, calc(100vw - 2 * var(--gutter)));
		max-height: calc(100dvh - var(--safe-top) - var(--dock) - 78px);
		overflow-y: auto;
		overflow-wrap: anywhere;
		overscroll-behavior: contain;
		padding: 10px;
		background: var(--card);
		border: 1px solid var(--line);
		border-radius: var(--radius-lg);
		box-shadow: var(--shadow);
	}

	.signed {
		padding: 4px 8px 8px;
		font-size: var(--text-xs);
		color: var(--muted);
		line-height: 1.45;
		overflow-wrap: anywhere;
	}

	.signed strong {
		color: var(--ink);
		font-weight: 700;
	}

	.menu .rule {
		margin-bottom: 6px;
	}

	.menu a,
	.menu :global(button) {
		display: flex;
		align-items: center;
		gap: 10px;
		width: 100%;
		min-height: 44px;
		padding: 0 8px;
		border: 0;
		border-radius: var(--radius-sm);
		background: transparent;
		color: var(--ink);
		text-align: left;
		text-decoration: none;
		font-weight: 600;
		font-size: var(--text-sm);
	}

	.menu a:hover,
	.menu :global(button):hover {
		background: color-mix(in srgb, var(--ink) 6%, transparent);
	}

	.menu :global(button) {
		color: var(--cinnabar-deep);
	}

	@media (max-width: 480px) {
		.name {
			display: none;
		}

		.trigger {
			padding: 4px 8px 4px 4px;
		}
	}
</style>
