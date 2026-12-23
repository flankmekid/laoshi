<script lang="ts">
	import { NAMES, SHELVES, thumbnail } from '$lib/room';
	import type { World } from '$lib/world.svelte';
	let { save, busy, picked=$bindable(), act }: {
		save:World; busy:boolean; picked:string; act:(op:string,key?:string,extra?:Record<string,unknown>)=>Promise<boolean>;
	} = $props();
	let shelf = $state(0);
	let owned = $derived(new Set(save.owned));
	let items = $derived(Object.entries(save.shop).filter(([,good]) => SHELVES[shelf][1].includes(good.place)));
	let good = $derived(save.shop[picked]);
	const placed = (id:string) => {
		const {place} = save.shop[id];
		return !!save.layout?.[place] && (save.styles?.[place] ?? place)===id;
	};
	let side = $derived(good?.slots.find(slot => slot!==save.layout?.[good.place]));
	/** The desk, bed, stool and shelf can be swapped but the room is never without one. */
	const FIXED = ['desk','bed','seat','books'];
	function source(id:string) {
		if (id==='tea') return 'A gift, for helping with everything at Grandma’s stall.';
		const chapter = save.cards.findIndex(card => card.id===save.shop[id].gift);
		return `A gift, for finishing chapter ${chapter+1}.`;
	}
	function pick(id:string) {
		picked = id;
		if (owned.has(id) && !placed(id)) void act('place',id);
	}
</script>

<div class="head">
	<div class="tabs">
		{#each SHELVES as [name],i}<button aria-pressed={shelf===i} onclick={() => {shelf=i;picked='';}}>{name}</button>{/each}
	</div>
	<div class="choice" aria-live="polite">
		{#if !good}<button class="btn btn-quiet btn-sm" disabled={busy} onclick={() => act('reset')}>Back to the first layout</button>
		{:else if !owned.has(picked)}
			{#if good.gift}<p>{source(picked)}</p>
			{:else}
				<button class="btn btn-primary btn-sm" disabled={busy || save.coins<good.price} onclick={() => act('buy',picked)}>Buy for {good.price} coins</button>
				{#if save.coins<good.price}<p>{good.price-save.coins} more to go</p>{/if}
			{/if}
		{:else if placed(picked)}
			{#if side}<button class="btn btn-ghost btn-sm" disabled={busy} onclick={() => act('place',picked,{slot:side})}>Move to the other {good.place==='scroll' ? 'wall' : 'side'}</button>{/if}
			{#if !FIXED.includes(good.place)}<button class="btn btn-ghost btn-sm" disabled={busy} onclick={async () => {if (await act('store',good.place)) picked='';}}>Put away</button>{/if}
		{/if}
	</div>
</div>
<ul>
	{#each items as [id,item] (id)}
		<li><button class="item" class:locked={!owned.has(id)} aria-pressed={picked===id} disabled={busy} onclick={() => pick(id)}>
			<img src={thumbnail(id)} alt=""/>
			<b>{NAMES[id]}</b>
			<small class:here={placed(id)}>{placed(id) ? 'In the room' : owned.has(id) ? 'Yours' : item.gift ? 'Story gift' : item.price+' coins'}</small>
		</button></li>
	{/each}
</ul>

<style>
	.head {display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:4px 16px}
	.tabs,.choice {display:flex;align-items:center;gap:8px;min-height:46px}
	.tabs {gap:2px}
	.tabs button {background:none;border:0;min-height:44px;padding:0 12px;color:var(--muted);font:600 var(--text-sm) var(--font-body)}
	.tabs button[aria-pressed=true] {color:var(--ink);box-shadow:inset 0 -2px var(--gold)}
	p {margin:0;font-size:var(--text-sm);color:var(--muted)}
	ul {list-style:none;margin:6px 0 0;padding:2px;display:flex;gap:8px;overflow-x:auto;scrollbar-width:thin}
	li {flex:0 0 118px}
	.item {width:100%;height:100%;display:grid;justify-items:center;align-content:start;gap:2px;padding:8px 6px;border:1px solid var(--line);border-radius:14px;background:#ffffff12;color:var(--ink);font:600 var(--text-xs)/1.25 var(--font-body)}
	.item:hover {background:#ffffff24}
	.item[aria-pressed=true] {border-color:var(--gold);background:#ffdc9124}
	img {width:64px;height:64px;object-fit:contain}
	.locked img {opacity:.6}
	small {color:var(--muted);font-weight:500}
	.here {color:var(--gold)}
	@media(max-width:560px) {li {flex-basis:98px} img {width:52px;height:52px}}
</style>
