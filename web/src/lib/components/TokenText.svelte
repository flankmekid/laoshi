<script lang="ts">
	import { appState } from '$lib/app.svelte';
	import { showsPinyin, writtenToken } from '$lib/script';
	import type { Token } from '$lib/types';
	import { wordPopup, type DeckSource } from '$lib/wordpopup.svelte';

	let {
		tokens = [],
		source = 'review',
		pinyin = true,
		sessionId = null,
		class: className = ''
	}: {
		tokens?: Token[];
		source?: DeckSource;
		/** False where the reading would give an answer away. */
		pinyin?: boolean;
		sessionId?: string | null;
		class?: string;
	} = $props();

	let settings = $derived(appState.me?.settings);
	let sentence = $derived(tokens.map((token) => token.text).join(''));
</script>

<!-- No line breaks between tokens: the text keeps its own spaces. -->
<span class="token-text {className}"
	>{#each tokens as token, index (index)}{#if token.lang === 'zh'}<button
				type="button"
				lang="zh"
				class="tok"
				class:is-new={token.is_new}
				onclick={() => wordPopup.show(token, source, { sentence, sessionId })}
				>{#if pinyin && showsPinyin(token, settings?.pinyin)}<ruby
						>{writtenToken(token, settings?.script)}<rt>{token.pinyin}</rt></ruby
					>{:else}{writtenToken(token, settings?.script)}{/if}</button
			>{:else}<span lang={token.lang === 'en' ? 'en' : undefined}>{token.text}</span>{/if}{/each}</span
>

<style>
	.token-text {
		white-space: pre-wrap;
		overflow-wrap: anywhere;
		line-height: 1.7;
	}

	.token-text:has(ruby) {
		line-height: 2.3;
	}

	.tok {
		display: inline;
		margin: 0;
		padding: 6px 1px;
		border: 0;
		border-radius: 5px;
		background: transparent;
		color: inherit;
		font: inherit;
		font-family: var(--font-cjk);
		line-height: inherit;
	}

	.tok:hover {
		background: color-mix(in srgb, var(--jade) 12%, transparent);
	}

	.is-new {
		box-shadow: inset 0 -2px 0 var(--sand);
	}

	rt {
		font-family: var(--font-body);
		font-size: 0.62em;
		color: var(--muted);
		user-select: none;
	}
</style>
