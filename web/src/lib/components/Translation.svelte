<script lang="ts">
	import type { TranslationMode } from '$lib/types';

	let {
		translation = '',
		mode = 'off'
	}: { translation?: string | null; mode?: TranslationMode } = $props();

	let revealed = $state(false);

	$effect(() => {
		// A new line or message starts folded again.
		translation;
		revealed = false;
	});
</script>

{#if translation && mode !== 'off'}
	{#if mode === 'always' || revealed}
		<p class="translation">{translation}</p>
	{:else}
		<button
			type="button"
			class="translation-reveal"
			onclick={() => (revealed = true)}
			aria-label="Show English translation"
		>
			Show translation
		</button>
	{/if}
{/if}

<style>
	.translation {
		margin: 8px 0 0;
		padding-top: 8px;
		border-top: 1px solid var(--line);
		font-size: var(--text-sm);
		line-height: 1.45;
		color: var(--muted);
	}

	.translation-reveal {
		display: inline-flex;
		align-items: center;
		min-height: 40px;
		margin-top: 6px;
		padding: 0 12px;
		border: 1px solid var(--line);
		border-radius: 999px;
		background: transparent;
		color: var(--muted);
		font-size: var(--text-xs);
		font-weight: 700;
	}

	.translation-reveal:hover {
		background: var(--jade-wash);
		color: var(--jade-deep);
	}
</style>
