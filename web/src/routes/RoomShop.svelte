<script lang="ts">
	import { onMount } from 'svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { appState } from '$lib/app.svelte';
	import { patchJson, postJson } from '$lib/api';
	import { sync } from '$lib/offline/sync.svelte';
	import { DEFAULT_INK, type InkSettings } from '$lib/ink/brush';
	import { available, inkKey, readInk, toggleInk, type Shop } from '$lib/ink/cosmetics';
	import { profileIconId } from '$lib/profileIcons';
	import { lookPicture, OUTFITS, shelves, toggleLook, tryOn, wearing, type Group } from '$lib/cosmetics';
	import CosmeticSample from './CosmeticSample.svelte';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import ProfileFace from '$lib/components/ProfileFace.svelte';

	type Item = Shop['items'][number];
	let { group = $bindable(), trying = $bindable(), onclose, onspend }: {
		group: Group;
		/** The item shown in the room, owned or not. */
		trying: string | null;
		onclose: () => void;
		onspend: () => void;
	} = $props();
	let shop = $state.raw<Shop | null>(null);
	let panel: HTMLElement;
	let confirming = $state(false);
	let buying = $state(false);
	let equipment = $state<InkSettings>({ ...DEFAULT_INK });
	let fireflies = $state(false);
	let changing = $state(false);
	let error = $state('');
	let owned = $derived(shop ? available(shop) : []);
	let layered = $derived(appState.me?.character.avatar_parts.renderer === 'rig');
	let groups = $derived(shop ? shelves(shop.items) : []);
	let items = $derived(groups.find((shelf) => shelf.name === group)?.items ?? []);
	let chosen = $derived(items.find((item) => item.id === trying));

	async function load() {
		error = '';
		try {
			shop = (await sync.read<Shop>('/api/shop')).data;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'The shop did not load.';
		}
	}

	onMount(() => {
		const opener = document.activeElement;
		panel.focus();
		void load();
		return () => opener instanceof HTMLElement && opener.focus();
	});

	function pick(name: Group) {
		group = name;
		trying = null;
		error = '';
	}

	async function buy(item: Item) {
		buying = true;
		error = '';
		try {
			await postJson(`/api/shop/${item.id}`);
			audioPlayer.cue('finish');
			await load();
			onspend();
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That did not work.';
		} finally {
			buying = false;
			confirming = false;
		}
	}

	$effect(() => {
		const user = appState.me?.user.id;
		if (!user) return;
		equipment = readInk(localStorage, user, owned);
		let stale = false;
		void sync.recall<boolean>('room-fireflies').then((active) => {
			if (!stale) fireflies = !!active;
		}).catch(() => {});
		return () => { stale = true; };
	});

	const blocked = (id: string) => id in OUTFITS && layered;

	function equipped(id: string) {
		if (appState.me && wearing(appState.me.settings, id)) return true;
		if (id === 'room-fireflies') return fireflies;
		return ['ink-' + equipment.color, 'paper-' + equipment.paper, 'seal-' + equipment.seal].includes(id);
	}

	async function toggle(id: string) {
		if (!appState.me || !owned.includes(id) || changing) return;
		changing = true;
		error = '';
		const off = equipped(id);
		try {
			const look = toggleLook(appState.me.settings, id);
			if (look) {
				await patchJson('/api/me', { settings: look });
				await appState.load();
			} else if (id === 'room-fireflies') {
				await sync.remember(id, !fireflies);
				fireflies = !fireflies;
				// The room reads the choice again with the profile.
				await appState.load();
			} else {
				const next = toggleInk(equipment, id, owned);
				localStorage.setItem(inkKey(appState.me.user.id), JSON.stringify(next));
				equipment = next;
			}
			if (off) trying = null;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Could not change this item.';
		} finally {
			changing = false;
		}
	}
</script>

<svelte:window onkeydown={(event) => event.key === 'Escape' && !confirming && onclose()} />

<section class="card" aria-label="Shop" tabindex="-1" bind:this={panel}>
	<header>
		<h2 class="section-title">Shop</h2>
		{#if shop}<strong aria-live="polite">{shop.coins} coins</strong>{/if}
		<button class="btn btn-quiet btn-icon" type="button" aria-label="Close the shop" onclick={onclose}>
			<Icon name="x" size={20} />
		</button>
	</header>
	<div class="groups">
		{#each groups as { name } (name)}
			<button class="btn btn-quiet btn-sm" type="button" aria-pressed={name === group}
				onclick={() => pick(name)}>{name}</button>
		{/each}
	</div>
	<div class="items">
		{#each items as item (item.id)}
			<button class="item" type="button" aria-pressed={item.id === trying}
				onclick={() => { error = ''; trying = item.id === trying ? null : item.id; }}>
				<span class="sample"><CosmeticSample id={item.id} /></span>
				<strong class="small">{item.title}</strong>
				<span class="small muted">
					{equipped(item.id) ? 'In use' : owned.includes(item.id) ? 'Owned' : `${item.price} coins`}
				</span>
			</button>
		{/each}
	</div>
	{#if error}<p class="error-box" role="alert">{error}</p>{/if}
	{#if chosen && shop}
		{@const inRoom = tryOn(chosen.id)}
		<footer>
			{#if inRoom.frame}
				<div class="large face">
					<ProfileFace icon={profileIconId(appState.me?.user.avatar_url)} frame={inRoom.frame} />
				</div>
			{:else if group === 'Ink' || group === 'Wall'}
				<div class="large"><CosmeticSample id={chosen.id} /></div>
			{/if}
			<div>
				<strong>{chosen.title}</strong>
				<p class="small muted">
					{chosen.description}
					{#if !lookPicture(chosen.id)}Applies on this device only.{/if}
				</p>
				{#if blocked(chosen.id)}
					<a class="small" href="/customize">Switch to Yue in Customize to wear this look.</a>
				{:else if !sync.online}
					<p class="small">Connect to buy something or change outfits, room items and frames.</p>
				{:else if !owned.includes(chosen.id) && shop.coins < chosen.price}
					<p class="small">{chosen.price - shop.coins} more coins to go.</p>
				{/if}
			</div>
			{#if owned.includes(chosen.id)}
				<button class="btn btn-primary btn-sm" type="button"
					disabled={changing || blocked(chosen.id) || (!!lookPicture(chosen.id) && !sync.online)}
					onclick={() => toggle(chosen.id)}>{equipped(chosen.id) ? 'Take off' : 'Use it'}</button>
			{:else}
				<button class="btn btn-primary btn-sm" type="button"
					disabled={shop.coins < chosen.price || !sync.online}
					onclick={() => (confirming = true)}>Buy</button>
			{/if}
		</footer>
	{:else}
		<p class="small muted hint">Tap something to try it. Owned items are free to switch.</p>
	{/if}
</section>

{#if confirming && chosen && shop}
	<ConfirmDialog title={'Buy ' + chosen.title + '?'} busy={buying}
		message={'You’ll have ' + (shop.coins - chosen.price) + ' coins left.'}
		confirmLabel={'Spend ' + chosen.price + ' coins'}
		onconfirm={() => buy(chosen)}
		oncancel={() => (confirming = false)} />
{/if}

<style>
	section {
		display: flex;
		flex-direction: column;
		gap: 10px;
		height: 100%;
		padding: 12px 16px 16px;
		outline: none;
	}

	header {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	header strong {
		margin-left: auto;
	}

	.groups {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
	}

	.groups [aria-pressed='true'] {
		background: var(--cinnabar-wash);
	}

	.items {
		flex: 1;
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(104px, 1fr));
		align-content: start;
		gap: 10px;
		min-height: 0;
		overflow-y: auto;
		overscroll-behavior: contain;
	}

	.item {
		display: grid;
		align-content: start;
		gap: 2px;
		padding: 6px;
		border: 1px solid var(--line);
		border-radius: var(--radius-sm);
		background: none;
		text-align: left;
	}

	.item:hover {
		border-color: var(--line-strong);
	}

	.item[aria-pressed='true'] {
		border-color: var(--cinnabar);
	}

	.sample {
		aspect-ratio: 1;
		overflow: hidden;
		border-radius: 6px;
	}

	footer {
		display: flex;
		align-items: center;
		gap: 14px;
		padding-top: 12px;
		border-top: 1px solid var(--line);
	}

	footer .btn {
		flex: none;
		margin-left: auto;
	}

	.large {
		flex: none;
		width: 92px;
		height: 92px;
		overflow: hidden;
		border-radius: var(--radius-sm);
	}

	.face {
		display: grid;
		place-items: center;
	}

	.face > :global(*) {
		transform: scale(1.9);
	}

	@media (max-width: 999px) {
		.groups {
			flex-wrap: nowrap;
			overflow-x: auto;
			scrollbar-width: none;
		}

		.groups .btn {
			flex: none;
		}

		.hint {
			display: none;
		}
	}

	@media (orientation: landscape) and (max-height: 500px) {
		section {
			gap: 4px;
			padding-block: 4px 8px;
		}

		footer {
			padding-top: 6px;
		}

		.large {
			width: 60px;
			height: 60px;
		}

		.face > :global(*) {
			transform: scale(1.2);
		}
	}

	@media (orientation: portrait) {
		section {
			padding-bottom: calc(14px + var(--safe-bottom));
			border-radius: var(--radius-lg) var(--radius-lg) 0 0;
		}
	}
</style>
