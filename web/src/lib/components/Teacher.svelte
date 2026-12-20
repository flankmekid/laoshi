<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import type { Outfit } from '$lib/cosmetics';
	import type { Activity } from '$lib/yue/pose';
	import Avatar from './Avatar.svelte';
	import Yue from './Yue.svelte';

	let { activity = 'resting', outfit }: { activity?: Activity; outfit?: Outfit } = $props();

	// Characters that were customized before Yue keep their layered picture.
	let layered = $derived(appState.me?.character.avatar_parts.renderer === 'rig');
</script>

{#if layered}
	<div class="rig"><Avatar /></div>
{:else if appState.me}
	<Yue {activity} {outfit} />
{/if}

<style>
	.rig {
		display: grid;
		place-items: end center;
		width: 100%;
		height: 100%;
	}

	.rig > :global(*) {
		width: min(100%, 420px);
	}
</style>
