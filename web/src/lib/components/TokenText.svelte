<script lang="ts">
	import type { Token } from '$lib/types';
	import { wordPopup, type DeckSource } from '$lib/wordpopup.svelte';

	let {
		tokens = [],
		source = 'review',
		class: className = ''
	}: { tokens?: Token[]; source?: DeckSource; class?: string } = $props();
</script>

<span class="token-text {className}">
	{#each tokens as token, index (index)}
		{#if token.lang === 'zh'}
			<button
				type="button"
				class="tok zh"
				class:is-new={token.is_new}
				class:over-allowance={token.over_allowance}
				onclick={() => wordPopup.show(token, source)}
				>{token.text}</button
			>
		{:else if token.lang === 'space'}
			<span class="tok space">{token.text}</span>
		{:else}
			<span class="tok {token.lang}">{token.text}</span>
		{/if}
	{/each}
</span>

<style>
	.token-text {
		white-space: pre-wrap;
		overflow-wrap: anywhere;
		line-height: 1.85;
	}

	.tok {
		font: inherit;
		color: inherit;
	}

	button.tok {
		display: inline;
		border: 0;
		margin: 0 -2px;
		padding: 6px 2px;
		background: transparent;
		border-radius: 5px;
		line-height: inherit;
		cursor: pointer;
	}

	button.tok:hover {
		background: color-mix(in srgb, var(--jade) 12%, transparent);
	}

	.tok.is-new {
		background: var(--sand-wash);
		box-shadow: inset 0 -2px 0 var(--sand);
	}

	.tok.over-allowance {
		box-shadow: inset 0 -2px 0 var(--cinnabar);
	}
</style>
