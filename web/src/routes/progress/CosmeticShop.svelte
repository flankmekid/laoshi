<script lang="ts">
	import { onMount } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import { patchJson } from '$lib/api';
	import { sync } from '$lib/offline/sync.svelte';
	import { DEFAULT_INK, inkColor, PAPERS, SEALS, type InkSettings } from '$lib/ink/brush';
	import { available, inkKey, readInk, toggleInk, type Shop } from '$lib/ink/cosmetics';
	import { lookPicture, OUTFITS, shelves, toggleLook, wearing } from '$lib/cosmetics';
	import Fireflies from '$lib/components/Fireflies.svelte';
	import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';

	type Item = Shop['items'][number];
	let { shop, buying, buy, shopError }: {
		shop: Shop; buying: string | null; buy: (id: string) => Promise<void>; shopError: string | null;
	} = $props();
	let selected = $state<Item | null>(null);
	let equipment = $state<InkSettings>({ ...DEFAULT_INK });
	let fireflies = $state(false);
	let changing = $state(false);
	let error = $state('');
	let lastAction = $state('');
	let owned = $derived(available(shop));
	let layered = $derived(appState.me?.character.avatar_parts.renderer === 'rig');

	// The catalog arrives after the browser first looks for the fragment.
	onMount(() => {
		if (location.hash === '#shop') document.getElementById('shop')?.scrollIntoView();
	});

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

	function equipped(id: string) {
		if (appState.me && wearing(appState.me.settings, id)) return true;
		if (id === 'room-fireflies') return fireflies;
		return ['ink-' + equipment.color, 'paper-' + equipment.paper, 'seal-' + equipment.seal].includes(id);
	}

	async function toggle(id: string) {
		if (!appState.me || !owned.includes(id) || changing) return;
		changing = true;
		lastAction = id;
		shopError = null;
		error = '';
		try {
			const look = toggleLook(appState.me.settings, id);
			if (look) {
				await patchJson('/api/me', { settings: look });
				await appState.load();
			} else if (id === 'room-fireflies') {
				await sync.remember(id, !fireflies);
				fireflies = !fireflies;
			} else {
				const next = toggleInk(equipment, id, owned);
				localStorage.setItem(inkKey(appState.me.user.id), JSON.stringify(next));
				equipment = next;
			}
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Could not change this item.';
		} finally {
			changing = false;
		}
	}
</script>

<section id="shop">
	<header><h2 class="section-title">Shop</h2><strong aria-live="polite">{shop.coins} coins</strong></header>
	<p class="small muted">Switch owned items for free. Ink and window choices apply on this device only.</p>
	{#if !sync.online}<p class="small">Connect to buy something or change outfits, desk items and frames.</p>{/if}
	{#if shop.preview}<p class="small">Preview mode is on. Try any item without spending coins.</p>{/if}
	{#each shelves(shop.items) as shelf (shelf.name)}
		<h3>{shelf.name}</h3>
		{#each shelf.items as item (item.id)}
			{@const sample = toggleInk(DEFAULT_INK, item.id, [item.id])}
			{@const active = equipped(item.id)}
			{@const picture = lookPicture(item.id)}
			{@const blocked = item.id in OUTFITS && layered}
			<div class="item">
				<div class="sample" aria-hidden="true" style:background-color={PAPERS[sample.paper].fill}>
					{#if picture}
						<img class:whole={!(item.id in OUTFITS)} src={picture} alt="" loading="lazy" />
					{:else if item.id === 'room-fireflies'}
						<img src="/yue/v1/study-sunset-landscape.jpg" alt="" loading="lazy" />
						<Fireflies />
					{:else if sample.seal && sample.seal !== 'none'}
						<span class="seal" style:background={SEALS[sample.seal].fill}>{SEALS[sample.seal].glyph}</span>
					{:else}
						<span class="grid" style:color={PAPERS[sample.paper].line}></span>
						<span lang="zh" style:color={inkColor(sample)}>永</span>
					{/if}
				</div>
				<div>
					<strong>{item.title}</strong>
					<p class="small muted">{item.description}</p>
					{#if blocked}
						<a class="small" href="/customize">Switch to Yue in Customize to wear this look.</a>
					{/if}
				</div>
				{#if item.owned || shop.preview}
					<button class="btn btn-ghost btn-sm" type="button" class:active
						aria-label={(active ? 'Unequip ' : 'Equip ') + item.title}
						disabled={changing || !appState.me || blocked || (!!picture && !sync.online)}
						onclick={() => toggle(item.id)}>{active ? 'Unequip' : 'Equip'}</button>
				{:else}
					<button class="btn btn-ghost btn-sm" type="button"
						aria-label={'Buy ' + item.title + ' for ' + item.price + ' coins'}
						disabled={buying !== null || shop.coins < item.price || !sync.online}
						onclick={() => { error = ''; selected = item; }}>{item.price} coins</button>
				{/if}
			</div>
			{#if (error || shopError) && item.id === lastAction}
				<p class="error-box" role="alert">{error || shopError}</p>
			{/if}
		{/each}
	{/each}
</section>

{#if selected}
	<ConfirmDialog title={'Buy ' + selected.title + '?'} busy={buying !== null}
		message={'You’ll have ' + (shop.coins - selected.price) + ' coins left.'}
		confirmLabel={'Spend ' + selected.price + ' coins'}
		onconfirm={async () => {
			if (!selected || buying) return;
			lastAction = selected.id;
			await buy(selected.id);
			selected = null;
		}}
		oncancel={() => (selected = null)} />
{/if}

<style>
	section { display: grid; gap: 10px; scroll-margin-top: 5rem; }
	header { display: flex; justify-content: space-between; align-items: baseline; }
	.item { display: grid; grid-template-columns: 64px minmax(0, 1fr) auto; align-items: center;
		gap: 8px 14px; padding-top: 10px; border-top: 1px solid var(--line); }
	.sample { display: grid; grid-template: 100% / 100%; place-items: center; position: relative; overflow: hidden;
		width: 64px; height: 64px; border-radius: 10px; font: 38px KaiTi, 'Songti SC', serif; container-type: size; }
	img { width: 100%; height: 100%; object-fit: cover; object-position: center top; }
	img.whole { object-fit: contain; padding: 5px; }
	h3 { margin: 14px 0 0; font-size: var(--text-base); }
	.seal { color: #fffdf8; padding: 4px; line-height: 1; }
	.grid { position: absolute; inset: 0; opacity: .35; }
	.grid::before, .grid::after { content: ''; position: absolute; inset: 50% 0 auto; border-top: 1px dashed; }
	.grid::after { transform: rotate(90deg); }
	button.active { color: var(--jade-deep); border-color: currentColor; }
	@media (max-width: 480px) {
		.item { grid-template-columns: 64px minmax(0, 1fr); }
		.item button { grid-column: 2; justify-self: start; }
	}
</style>
