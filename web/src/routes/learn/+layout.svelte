<script lang="ts">
	import { page } from '$app/state';
	import { audioPlayer } from '$lib/audio.svelte';
	import InkStudio from '../ink/InkStudio.svelte';

	let { children } = $props();
	let dialog = $state<HTMLDialogElement>();
	$effect(() => {
		if (!dialog || page.state.practiceText === undefined) return;
		audioPlayer.stop();
		dialog.showModal();
	});
</script>

{@render children()}
{#if page.state.practiceText !== undefined}
	<dialog bind:this={dialog} aria-label="Handwriting practice"
		oncancel={(event) => { event.preventDefault(); history.back(); }}>
		<InkStudio />
	</dialog>
{/if}

<style>
	dialog {
		width: 100%;
		height: 100dvh;
		max-width: none;
		max-height: none;
		padding: 0;
		border: 0;
		margin: 0;
		color: var(--ink);
		background: var(--paper);
		overscroll-behavior: contain;
	}

	:global(body:has(dialog[aria-label="Handwriting practice"][open])) {
		overflow: hidden;
	}
</style>
