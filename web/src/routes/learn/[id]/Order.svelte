<script lang="ts">
	import { audioPlayer } from '$lib/audio.svelte';
	import type { OrderStep } from '$lib/lesson';

	let { step, onanswer }: { step: OrderStep; onanswer: (right: boolean) => void } = $props();

	/** Tiles by position, because a sentence can use the same word twice. */
	let placed = $state<number[]>([]);
	let checked = $state(false);

	let right = $derived(placed.map((tile) => step.tiles[tile]).join(' ') === step.answer.join(' '));

	function check() {
		checked = true;
		audioPlayer.cue(right ? 'correct' : 'retry');
		onanswer(right);
	}
</script>

<div class="order">
	<p class="prompt">{step.prompt}</p>
	<div class="sentence" aria-label="Your sentence">
		{#each placed as tile (tile)}
			<button
				type="button"
				lang="zh"
				disabled={checked}
				onclick={() => (placed = placed.filter((other) => other !== tile))}
				aria-label={`Take back ${step.tiles[tile]}`}>{step.tiles[tile]}</button
			>
		{:else}
			<span class="muted">Tap the words in order</span>
		{/each}
		{#if placed.length}<span lang="zh" class="cjk">{step.end}</span>{/if}
	</div>
	<div class="tiles">
		{#each step.tiles as text, tile (tile)}
			<button
				type="button"
				lang="zh"
				disabled={checked || placed.includes(tile)}
				onclick={() => (placed = [...placed, tile])}>{text}</button
			>
		{/each}
	</div>
	{#if !checked}
		<button
			class="btn btn-primary"
			type="button"
			disabled={placed.length < step.tiles.length}
			onclick={check}>Check</button
		>
	{:else}
		<div role="status" class:study-success={right}>
			<strong>{right ? 'Correct.' : 'Not this time.'}</strong>
			{#if !right}<p lang="zh" class="cjk answer">{step.answer.join('')}{step.end}</p>{/if}
			<p>{step.why}</p>
		</div>
	{/if}
</div>

<style>
	.order {
		display: grid;
		gap: 14px;
	}

	.prompt {
		font-size: 1.25rem;
	}

	.sentence,
	.tiles {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px;
		min-height: 66px;
	}

	.sentence {
		padding: 8px 0;
		border-bottom: 2px solid var(--line-strong);
	}

	.sentence button,
	.tiles button {
		min-height: 50px;
		padding: 6px 16px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card);
		font-family: var(--font-cjk);
		font-size: 1.3rem;
	}

	.sentence button:disabled {
		opacity: 1;
	}

	.tiles button:disabled {
		opacity: 0.25;
	}

	.answer {
		font-size: 1.3rem;
	}
</style>
