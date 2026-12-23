<script lang="ts">
	import type { Block } from '$lib/world.svelte';
	let { block }: { block:Block } = $props();
	let parts = $derived(block.card!.split('|'));
</script>

{#if block.scene==='application'}
	<div class="letter">
		<small>留学　 /　 Exchange office</small>
		<h2>{parts[1]}</h2>
		{#if parts[2]}<p>{parts[2]}</p>{/if}
		<div class="stamp" aria-hidden="true">留<br/>学</div>
	</div>
{:else}
	<div class="note">
		{#if block.id==='horse' || block.id==='slip'}
			<svg viewBox="0 0 100 90" width="70" role="img" aria-label="Yue’s drawing of a horse">
				<path fill="#734334" d="M75 26Q97 31 91 86H58L45 47Z"/>
				<path fill="#cf8658" stroke="#573727" stroke-width="3" d="M30 33Q17 2 28 9L46 21L60 20Q78 -6 76 16L73 33Q77 46 64 58L45 78Q16 88 10 69Q6 58 26 45Z"/>
				<path fill="#f3c59a" d="M11 63Q18 49 37 63T30 79Q10 79 11 63Z"/>
				<path stroke="#422b26" stroke-width="5" stroke-linecap="round" d="M35 32l5 -3m11 1 11 4 M38 41v2m17 -1v2M19 64h1m11 3h1"/>
			</svg>
		{/if}
		<div><small>{parts[0]}</small><b>{parts[1]}</b>{parts[2]??''}</div>
	</div>
{/if}

<style>
	.letter,.note {text-shadow:none;letter-spacing:normal;line-height:1.5}
	.note {display:flex;align-items:center;gap:14px;width:fit-content;background:#fff2d6;color:#493923;border-radius:10px;padding:10px 16px;margin:4px 0;font-size:.95rem}
	.note small,.note b {display:block}
	.note small {text-transform:uppercase;letter-spacing:.11em;color:#735740;font-size:.72rem}
	.note b {font-size:1.18rem;line-height:1.45}
	.letter {position:relative;font-size:1rem;width:min(100%,500px);background:#fff8e9;box-shadow:0 12px 36px #20180538;color:#352a20;padding:clamp(20px,4vw,36px);border-radius:4px;margin-bottom:10px}
	.letter small {display:block;color:#836b58;border-bottom:1px solid #ccbba6;padding-bottom:12px}
	.letter h2 {font:500 clamp(1.25rem,3vw,2rem) var(--font-display);margin:18px 38px 4px 0}
	.letter p {margin:0}
	.stamp {position:absolute;bottom:15%;right:5%;border:2px solid;color:#ab482e;padding:3px;transform:rotate(8deg);line-height:1.1}
	@media(max-height:520px){.letter{padding:12px}.stamp{display:none}}
</style>
