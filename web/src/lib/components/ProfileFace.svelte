<script lang="ts">
	import type { Frame } from '$lib/cosmetics';
	import ProfileIcon from './ProfileIcon.svelte';

	let { icon, frame = 'none' }: { icon: string; frame?: Frame } = $props();
</script>

<span class="face" class:framed={frame !== 'none'} aria-hidden="true">
	<span class="disc"><ProfileIcon name={icon} size={frame === 'none' ? 22 : 17} /></span>
	{#if frame !== 'none'}<img src="/yue/v1/frame/{frame}.webp" alt="" />{/if}
</span>

<style>
	.face {
		position: relative;
		display: grid;
		place-items: center;
		flex: none;
		width: 36px;
		height: 36px;
	}

	.disc {
		display: grid;
		place-items: center;
		width: 100%;
		height: 100%;
		border-radius: 50%;
		background: var(--solid);
		color: var(--on-solid);
	}

	/* The opening is 58% of the frame's picture. The disc tucks a little under its edge. */
	.framed .disc {
		width: 29px;
		height: 29px;
	}

	img {
		position: absolute;
		inset: -5px;
		width: 46px;
		height: 46px;
		max-width: none;
	}
</style>
