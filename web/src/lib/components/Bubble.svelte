<script lang="ts">
	import { postJson } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import { hanziIn } from '$lib/ink/strokes';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Message } from '$lib/types';
	import Icon from './Icon.svelte';
	import PrivateImage from './PrivateImage.svelte';
	import TokenText from './TokenText.svelte';
	import Translation from './Translation.svelte';

	let { message }: { message: Message } = $props();

	let mine = $derived(message.role === 'user');
	let corrections = $derived(message.extra?.corrections ?? []);
	let tips = $derived(message.extra?.tips ?? []);
	let sources = $derived(message.extra?.sources ?? []);
	let loading = $state(false);
	let error = $state<string | null>(null);
	let kept = $state(false);

	async function listen() {
		if (audioPlayer.playing) return audioPlayer.stop();
		loading = true;
		error = null;
		try {
			await audioPlayer.unlock();
			const { audio_url } = await postJson<{ audio_url: string }>(
				`/api/messages/${message.id}/audio`
			);
			if (!(await audioPlayer.play(audio_url))) error = audioPlayer.error;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'Audio could not be played.';
		} finally {
			loading = false;
		}
	}

	function keep() {
		kept = true;
		void sync.record({
			notebook: {
				kind: 'sentence',
				title: message.text.slice(0, 200),
				body: message.translation ?? '',
				session_id: message.session_id,
				data: {}
			}
		});
	}
</script>

<article class:mine aria-label={mine ? 'You' : appState.me?.character.name}>
	{#each message.images ?? [] as image (image.url)}
		<PrivateImage {...image} />
	{/each}
	{#if message.text}
		<div class="bubble">
			{#if message.tokens.length}
				<TokenText tokens={message.tokens} source="chat" sessionId={message.session_id} />
			{:else}
				<span class="plain">{message.text}</span>
			{/if}
			{#if !mine}
				<Translation translation={message.translation} mode={appState.me?.translation_mode} />
			{/if}
			{#if sources.length}
				<ul class="sources" aria-label="Sources">
					{#each sources as source (source.url)}
						<li>
							<a href={source.url} target="_blank" rel="noreferrer noopener">{source.title}</a>
							<span class="muted">{source.site}</span>
						</li>
					{/each}
				</ul>
			{/if}
		</div>
	{/if}

	{#each corrections as correction, index (index)}
		<p class="aside">
			<s lang="zh" class="cjk">{correction.original}</s>
			<strong lang="zh" class="cjk">{correction.corrected}</strong>
			{correction.note}
		</p>
	{/each}
	{#each tips as tip (tip.text)}
		<p class="aside">
			Also natural: <strong lang="zh" class="cjk">{tip.text}</strong>
			{tip.note}
		</p>
	{/each}

	{#if !mine}
		<div class="tools">
			<button type="button" onclick={listen} disabled={loading} aria-label="Listen">
				{#if loading}<span class="spinner"></span>{:else}<Icon name="volume" size={17} />{/if}
			</button>
			{#if hanziIn(message.text).length}
				<button
					type="button"
					onclick={keep}
					disabled={kept}
					aria-label={kept ? 'In your Notebook' : 'Save to Notebook'}
				>
					<Icon name={kept ? 'check' : 'note'} size={17} />
				</button>
			{/if}
			{#if error}<span class="tiny" role="alert">{error}</span>{/if}
		</div>
	{/if}
</article>

<style>
	article {
		display: grid;
		justify-items: start;
		gap: 4px;
		max-width: min(88%, 620px);
	}

	.mine {
		justify-self: end;
		justify-items: end;
	}

	.bubble {
		padding: 9px 15px;
		border: 1px solid var(--line);
		border-radius: 18px 18px 18px 5px;
		background: var(--card-bright);
		font-size: 1.1rem;
	}

	.mine .bubble {
		border-color: transparent;
		border-radius: 18px 18px 5px 18px;
		background: var(--jade-wash);
	}

	.plain {
		white-space: pre-wrap;
		overflow-wrap: anywhere;
	}

	.aside {
		max-width: 46ch;
		padding: 2px 6px;
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	.aside .cjk {
		font-size: 1.05rem;
	}

	.aside s {
		margin-right: 6px;
		color: var(--muted);
	}

	.sources {
		display: grid;
		gap: 2px;
		margin: 8px 0 4px;
		padding: 8px 0 0;
		border-top: 1px solid var(--line);
		list-style: none;
		font-size: var(--text-sm);
	}

	.tools {
		display: flex;
		align-items: center;
	}

	.tools button {
		display: grid;
		place-items: center;
		width: 40px;
		height: 34px;
		padding: 0;
		border: 0;
		border-radius: 8px;
		background: none;
		color: var(--muted);
	}

	.tools button:hover:not(:disabled) {
		color: var(--ink);
	}

	.tools .spinner {
		width: 16px;
		height: 16px;
	}

	@media (pointer: coarse) {
		.tools button {
			width: 46px;
			height: 44px;
		}
	}
</style>
