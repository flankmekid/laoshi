<script lang="ts">
	import type { Memory } from '$lib/chapters';
	let { memories }: { memories:Memory[] } = $props();
	let at = $state(0);
	let viewer = $state<HTMLDialogElement>();
	let shown = $derived(memories[at]);
	export function open(index=0) {
		at = index;
		viewer?.showModal();
	}
	const step = (by:number) => at = (at+by+memories.length)%memories.length;
	function key(event:KeyboardEvent) {
		if (event.key==='ArrowRight') step(1);
		else if (event.key==='ArrowLeft') step(-1);
	}
</script>

<dialog bind:this={viewer} aria-label={shown?.title} onkeydown={key} onclick={() => viewer?.close()}>
	{#if shown}
		<img src={shown.full} alt={shown.title}/>
		<!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
		<div class="bar" onclick={(event) => event.stopPropagation()}>
			<button aria-label="Previous memory" onclick={() => step(-1)}>‹</button>
			<p>{shown.title}</p>
			<button aria-label="Next memory" onclick={() => step(1)}>›</button>
			<button class="close" onclick={() => viewer?.close()}>Close</button>
		</div>
	{/if}
</dialog>

<style>
	dialog {width:100%;height:100dvh;max-width:none;max-height:none;border:0;padding:0;background:#090c0ff2;color:#fffaf1;cursor:zoom-out}
	dialog[open] {display:grid;grid-template-rows:minmax(0,1fr) auto}
	dialog img {width:100%;height:100%;object-fit:contain;padding:calc(var(--safe-top) + 16px) 16px 0}
	.bar {cursor:auto;display:flex;align-items:center;justify-content:center;gap:10px;padding:10px 16px calc(14px + var(--safe-bottom))}
	.bar p {margin:0;flex:0 1 24em;text-align:center;font:500 1.1rem var(--font-display)}
	.bar button {min-width:48px;min-height:48px;text-align:center;font-size:1.6rem}
	.bar .close {font-size:var(--text-sm)}
	button {background:none;border:0;padding:0;color:inherit;font:600 var(--text-sm)/1.35 var(--font-body)}
</style>
