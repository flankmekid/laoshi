<script lang="ts">
	import type { Line } from '$lib/types';
	import type { DeckSource } from '$lib/wordpopup.svelte';
	import SpeakButton from './SpeakButton.svelte';
	import TokenText from './TokenText.svelte';

	let {
		lines,
		translated = true,
		modern = false,
		large = false,
		source = 'reader'
	}: {
		lines: Line[];
		translated?: boolean;
		/** Show the line the way people would say it today. */
		modern?: boolean;
		large?: boolean;
		source?: DeckSource;
	} = $props();
</script>

<ul class:large>
	{#each lines as line, index (index)}
		<li>
			<div>
				<p class="zh"><TokenText tokens={line.tokens} {source} /></p>
				{#if modern && line.modern}<p lang="zh" class="cjk modern">{line.modern}</p>{/if}
				{#if translated && line.en}<p class="muted small">{line.en}</p>{/if}
			</div>
			<SpeakButton text={line.zh} name={`Hear line ${index + 1}`} />
		</li>
	{/each}
</ul>

<style>
	ul {
		display: grid;
		gap: 14px;
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 14px;
	}

	.zh {
		font-size: 1.3rem;
	}

	.large .zh {
		font-size: 1.65rem;
	}

	.modern {
		font-size: 1.05rem;
		color: var(--jade-deep);
	}
</style>
