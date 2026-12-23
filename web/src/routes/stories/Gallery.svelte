<script lang="ts">
	import type { Memory } from '$lib/chapters';
	import MemoryViewer from '$lib/components/MemoryViewer.svelte';
	let { slots }: { slots:(Memory|undefined)[] } = $props();
	let kept = $derived(slots.filter(slot => !!slot));
	let viewer:MemoryViewer;
</script>


<h2>Memories <small>{kept.length} of {slots.length}</small></h2>
<ul>
	{#each slots as slot}
		<li>
			{#if slot}
				<button onclick={() => viewer.open(kept.indexOf(slot))}><img class:whole={slot.id==='key'} loading="lazy" src={slot.thumb} alt=""/><span>{slot.title}</span></button>
			{:else}<div class="empty" role="img" aria-label="Not found yet">?</div>{/if}
		</li>
	{/each}
</ul>
<MemoryViewer bind:this={viewer} memories={kept}/>

<style>
	h2 {font:500 var(--text-xl) var(--font-display)}
	small {font:var(--text-sm) var(--font-body);color:var(--muted);margin-left:.5em}
	ul {list-style:none;margin:0;padding:0;display:grid;gap:clamp(10px,1.4vw,20px);grid-template-columns:repeat(auto-fill,minmax(min(44%,220px),1fr))}
	li button,.empty {width:100%;height:100%}
	button {background:none;border:0;padding:0;color:inherit;font:600 var(--text-sm)/1.35 var(--font-body);text-align:left}
	li img,.empty {display:block;aspect-ratio:4/3;border-radius:14px;margin-bottom:8px;height:auto}
	li img {width:100%;object-fit:cover;border:1px solid #fff3;transition:transform .25s}
	li img.whole {object-fit:contain;background:#0006;padding:12%}
	li button:hover img {transform:scale(1.02)}
	.empty {display:grid;place-items:center;border:1px dashed #fff4;background:#0004;color:var(--muted);font:500 1.8rem var(--font-display)}
</style>
