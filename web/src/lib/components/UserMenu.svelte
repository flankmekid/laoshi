<script lang="ts">
	import { appear } from '$lib/enter';
	import { appState } from '$lib/app.svelte';
	import { profileIconId } from '$lib/profileIcons';
	import Icon from './Icon.svelte';
	import ProfileIcon from './ProfileIcon.svelte';
	import SignOut from './SignOut.svelte';

	let open = $state(false);
	let details = $state<HTMLDetailsElement | null>(null);

	let user = $derived(appState.me?.user);
	let displayName = $derived(user?.display_name || user?.email?.split('@')[0] || 'You');
	let icon = $derived(profileIconId(user?.avatar_url));

	function close() {
		open = false;
		if (details) details.open = false;
	}

	function toggle(event: Event) {
		const target = event.currentTarget as HTMLDetailsElement;
		open = target.open;
		const menu = target.querySelector<HTMLElement>('.menu');
		if (open && menu) appear(menu, -6);
	}
</script>

<details class="user-menu" bind:this={details} ontoggle={toggle}>
	<summary class="trigger" aria-label="Your profile menu">
		<span class="face" aria-hidden="true"><ProfileIcon name={icon} size={22} /></span>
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
		color: var(--muted);
	}

	details[open] .trigger {
		background: var(--card-bright);
		border-color: var(--line-strong);
	}

	.face {
		display: grid;
		place-items: center;
		width: 36px;
		height: 36px;
		border-radius: 50%;
		background: var(--solid);
		color: var(--on-solid);
		font-family: var(--font-body);
		font-size: 0.95rem;
		font-weight: 700;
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
		width: 252px;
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
