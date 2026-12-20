<script lang="ts">
	import { DEFAULT_INK, inkColor, PAPERS, SEALS } from '$lib/ink/brush';
	import { toggleInk } from '$lib/ink/cosmetics';
	import { lookPicture, OUTFITS } from '$lib/cosmetics';
	import Fireflies from '$lib/components/Fireflies.svelte';

	let { id }: { id: string } = $props();

	let ink = $derived(toggleInk(DEFAULT_INK, id, [id]));
	let picture = $derived(lookPicture(id));
</script>

<span class="sample" aria-hidden="true" style:background-color={PAPERS[ink.paper].fill}>
	{#if picture}
		<img class:whole={!(id in OUTFITS)} src={picture} alt="" loading="lazy" />
	{:else if id === 'room-fireflies'}
		<img src="/yue/v1/study-sunset-landscape.jpg" alt="" loading="lazy" />
		<Fireflies />
	{:else if ink.seal && ink.seal !== 'none'}
		<span class="glyph seal" style:background={SEALS[ink.seal].fill}>{SEALS[ink.seal].glyph}</span>
	{:else}
		<span class="grid" style:color={PAPERS[ink.paper].line}></span>
		<span class="glyph" lang="zh" style:color={inkColor(ink)}>永</span>
	{/if}
</span>

<style>
	.sample {
		position: relative;
		display: grid;
		grid-template: 100% / 100%;
		place-items: center;
		width: 100%;
		height: 100%;
		overflow: hidden;
		container-type: size;
	}

	img {
		width: 100%;
		height: 100%;
		object-fit: cover;
		object-position: center top;
	}

	img.whole {
		object-fit: contain;
		padding: 8%;
	}

	.glyph {
		font: 60cqmin KaiTi, 'Songti SC', serif;
	}

	.seal {
		padding: 6cqmin;
		color: #fffdf8;
		line-height: 1;
	}

	.grid {
		position: absolute;
		inset: 0;
		opacity: 0.35;
	}

	.grid::before,
	.grid::after {
		content: '';
		position: absolute;
		inset: 50% 0 auto;
		border-top: 1px dashed;
	}

	.grid::after {
		inset: 0 auto 0 50%;
		border-top: 0;
		border-left: 1px dashed;
	}
</style>
