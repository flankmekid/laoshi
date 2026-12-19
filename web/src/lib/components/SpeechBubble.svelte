<script lang="ts">
	import { enter } from '$lib/enter';
	import type { Snippet } from 'svelte';
	import { appState } from '$lib/app.svelte';
	import type { Token } from '$lib/types';
	import TokenText from './TokenText.svelte';
	import Translation from './Translation.svelte';

	let {
		tokens,
		compact = false,
		translation = null,
		sessionId = null,
		children
	}: {
		tokens: Token[];
		compact?: boolean;
		translation?: string | null;
		sessionId?: string | null;
		children?: Snippet;
	} = $props();
</script>

<div class="speech" class:compact use:enter aria-live="polite">
	<div class="words"><TokenText {tokens} source="chat" {sessionId} /></div>
	{#key translation}
		<Translation {translation} mode={appState.me?.translation_mode} />
	{/key}
	{#if children}<div class="actions">{@render children()}</div>{/if}
</div>

<style>
	.speech {
		max-height: 34dvh;
		padding: 14px 16px 10px;
		overflow-y: auto;
		border: 1px solid color-mix(in srgb, var(--ink) 9%, transparent);
		border-radius: var(--radius-lg);
		background: color-mix(in srgb, var(--card-bright) 89%, transparent);
		backdrop-filter: blur(14px);
		box-shadow: var(--shadow);
	}

	.words {
		font-size: clamp(1.3rem, 2.4vw, 1.55rem);
	}

	.compact {
		position: relative;
		padding-block: 10px 14px;
	}

	.compact .words {
		padding-right: 48px;
		min-height: 48px;
	}

	.compact .actions {
		position: absolute;
		top: 10px;
		right: 10px;
		margin: 0;
		color: var(--jade);
	}

	.actions {
		display: flex;
		align-items: center;
		gap: 4px;
		margin-top: 4px;
	}
</style>
