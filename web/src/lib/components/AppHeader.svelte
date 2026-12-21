<script lang="ts">
	import { page } from '$app/state';
	import RoomSound from './RoomSound.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import { spoken } from '$lib/labels';
	import Icon from './Icon.svelte';
	import UserMenu from './UserMenu.svelte';

	let waiting = $derived(
		`${sync.pending} ${sync.pending === 1 ? 'change' : 'changes'} saved on this device`
	);
</script>

<header>
	<UserMenu />
	<div class="side">
		{#if !sync.online}
			<span class="chip state" role="status">Offline{sync.pending ? `, ${waiting}` : ''}</span>
		{:else if sync.pending > 0}
			<span class="chip state" role="status">{waiting}</span>
		{/if}
		{#if page.url.pathname === '/'}<RoomSound />{/if}
		<a class="ink" href="/notebook" aria-label={spoken('notebook')}><Icon name="note" size={21} /></a>
		<a class="ink" href="/ink" aria-label={spoken('ink')}><Icon name="brush" size={21} /></a>
	</div>
</header>

<style>
	header {
		position: relative;
		z-index: 30;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		padding: calc(12px + var(--safe-top)) var(--gutter) 0;
	}

	.side {
		display: flex;
		align-items: center;
		gap: 10px;
		min-width: 0;
	}

	.state {
		white-space: normal;
	}

	.ink {
		display: grid;
		place-items: center;
		flex: none;
		width: 46px;
		height: 46px;
		border: 1px solid var(--line);
		border-radius: 50%;
		background: var(--card);
	}

	.ink:hover {
		background: var(--card-bright);
	}
</style>
