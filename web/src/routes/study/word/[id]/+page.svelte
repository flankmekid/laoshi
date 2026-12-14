<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { api, postJson, ApiError } from '$lib/api';
	import { appState } from '$lib/app.svelte';
	import { audioPlayer } from '$lib/audio.svelte';
	import type { Word } from '$lib/types';
	import { bandName } from '$lib/format';
	import Icon from '$lib/components/Icon.svelte';

	let wordId = $derived(page.params.id ?? '');
	let word = $state<Word | null>(null);
	let loading = $state(true);
	let error = $state<string | null>(null);
	let adding = $state(false);
	let addError = $state<string | null>(null);
	let audioError = $state<string | null>(null);
	let speaking = $state(false);

	let sourceLabel = $derived(
		word?.source === 'hsk30'
			? 'HSK 3.0 syllabus'
			: word?.source === 'cc-cedict'
				? 'CC-CEDICT'
				: word?.source === 'user'
					? 'From your reading'
					: word?.source ?? ''
	);

	async function load() {
		loading = true;
		error = null;
		try {
			word = await api<Word>(`/api/words/${wordId}`);
		} catch (cause) {
			error = cause instanceof ApiError ? cause.message : 'Could not load this word.';
		} finally {
			loading = false;
		}
	}

	async function add() {
		if (!word || adding) return;
		adding = true;
		addError = null;
		try {
			await postJson('/api/words/deck', {
				items: [{ word_id: word.id }],
				added_from: 'review'
			});
			word = { ...word, in_deck: true };
			void appState.load();
		} catch (cause) {
			addError = cause instanceof ApiError ? cause.message : 'Could not add this word.';
		} finally {
			adding = false;
		}
	}

	async function speak() {
		if (!word || speaking) return;
		speaking = true;
		audioError = null;
		try {
			await audioPlayer.unlock();
			const result = await postJson<{ audio_url: string }>('/api/voice/tts', {
				text: word.hanzi
			});
			const ok = await audioPlayer.play(result.audio_url);
			if (!ok) audioError = audioPlayer.error ?? 'Audio could not be played.';
		} catch (cause) {
			audioError =
				cause instanceof ApiError ? cause.message : 'Voice is not available right now.';
		} finally {
			speaking = false;
		}
	}

	onMount(() => {
		void load();
		return () => audioPlayer.stop();
	});
</script>

<svelte:head>
	<title>{word ? `${word.hanzi} · ` : ''}Study · laoshi</title>
</svelte:head>

<main class="page word-page">
	<a class="back-link" href="/study"><Icon name="arrow-left" size={18} /> Study</a>

	{#if loading}
		<div class="word-card-detail card" aria-busy="true">
			<div class="skeleton" style="height: 32px; width: 32%"></div>
			<div class="skeleton" style="height: 120px; width: 24%"></div>
			<div class="skeleton" style="height: 20px; width: 60%"></div>
		</div>
	{:else if error || !word}
		<div class="empty-state">
			<strong>{error ?? 'Word not found.'}</strong>
			<a class="btn btn-ghost" href="/study">Back to Study</a>
		</div>
	{:else}
		<article class="word-card-detail card rise-in">
			<div class="word-top">
				<div>
					<div class="hanzi cjk-display">{word.hanzi}</div>
					{#if word.traditional && word.traditional !== word.hanzi}
						<div class="traditional cjk-display">{word.traditional}</div>
					{/if}
					<div class="pinyin">{word.pinyin}</div>
				</div>
				<div class="word-badges">
					<span class="chip chip-band">{bandName(word.hsk_band)}</span>
					<span class="chip">{sourceLabel}</span>
					{#if word.known}
						<span class="chip chip-known">Known</span>
					{:else if word.in_deck}
						<span class="chip">In your deck</span>
					{/if}
				</div>
			</div>

			{#if word.meanings?.length}
				<ul class="meanings">
					{#each word.meanings as meaning (meaning)}
						<li>{meaning}</li>
					{/each}
				</ul>
			{:else}
				<p class="muted">No English gloss is stored for this word yet.</p>
			{/if}

			{#if word.example_zh}
				<blockquote class="example">
					<span class="cjk example-zh">{word.example_zh}</span>
					{#if word.example_pinyin}<span class="example-pinyin">{word.example_pinyin}</span>{/if}
					{#if word.example_en}<span class="example-en">{word.example_en}</span>{/if}
				</blockquote>
			{/if}

			{#if word.pos?.length}
				<p class="pos"><span class="label">Part of speech</span> {word.pos.join(', ')}</p>
			{/if}

			<div class="word-actions">
				<button class="btn btn-ghost" type="button" onclick={speak} disabled={speaking}>
					<Icon name="volume" size={18} />
					{speaking ? 'Loading voice…' : 'Hear it'}
				</button>
				{#if word.known}
					<span class="chip chip-known in-deck"><Icon name="check" size={15} /> Already known</span>
				{:else if word.in_deck}
					<span class="chip in-deck"><Icon name="check" size={15} /> In your deck</span>
				{:else}
					<button class="btn btn-primary" type="button" onclick={add} disabled={adding}>
						<Icon name="plus" size={18} />
						{adding ? 'Adding…' : 'Add to deck'}
					</button>
				{/if}
			</div>

			{#if word.in_deck && word.reps !== undefined}
				<p class="fsrs muted tiny">
					FSRS: {word.reps} review{word.reps === 1 ? '' : 's'}
					{#if word.due}
						· next due {new Date(word.due).toLocaleDateString(undefined, {
							month: 'short',
							day: 'numeric'
						})}
					{/if}
					{#if word.known}· known{/if}
				</p>
			{/if}
			{#if audioError}
				<p class="error-box" role="alert">{audioError}</p>
			{/if}
			{#if addError}
				<p class="error-box" role="alert">{addError}</p>
			{/if}
		</article>
	{/if}
</main>

<style>
	.word-page {
		max-width: 800px;
		display: grid;
		align-content: start;
		gap: 10px;
	}

	.word-card-detail {
		display: grid;
		gap: 20px;
		margin-top: 4px;
		padding: clamp(22px, 4vw, 40px);
		background: var(--card-bright);
	}

	.word-top {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 16px;
	}

	.hanzi {
		font-family: var(--font-cjk-display);
		font-size: clamp(4rem, 12vw, 6.5rem);
		line-height: 1.05;
		letter-spacing: 0.04em;
	}

	.traditional {
		font-size: 1.3rem;
		color: var(--muted);
	}

	.pinyin {
		margin-top: 6px;
		font-family: var(--font-display);
		font-style: italic;
		font-size: 1.45rem;
		color: var(--cinnabar-deep);
	}

	.word-badges {
		display: flex;
		flex-wrap: wrap;
		justify-content: flex-end;
		gap: 6px;
	}

	.meanings {
		display: grid;
		gap: 6px;
		margin: 0;
		padding: 0;
		list-style: none;
		font-size: 1.12rem;
	}

	.meanings li {
		padding-left: 18px;
		position: relative;
	}

	.meanings li::before {
		content: '';
		position: absolute;
		left: 2px;
		top: 0.62em;
		width: 7px;
		height: 7px;
		border-radius: 50%;
		background: var(--cinnabar-fill);
		opacity: 0.75;
	}

	.example {
		display: grid;
		gap: 5px;
		margin: 0;
		padding: 16px 18px;
		border-left: 3px solid var(--sand);
		background: color-mix(in srgb, var(--sand-wash) 38%, transparent);
		border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
	}

	.example-zh {
		font-size: 1.3rem;
		line-height: 1.5;
	}

	.example-pinyin {
		font-family: var(--font-display);
		font-style: italic;
		color: var(--ink-soft);
	}

	.example-en {
		font-size: var(--text-sm);
		color: var(--muted);
	}

	.pos {
		font-size: var(--text-sm);
		color: var(--ink-soft);
	}

	.pos .label {
		margin-right: 6px;
	}

	.word-actions {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 10px;
		padding-top: 4px;
	}

	.in-deck {
		min-height: 44px;
		min-width: 0;
		padding: 0 14px;
		font-size: var(--text-sm);
	}

	.fsrs {
		margin-top: -6px;
	}

	@media (max-width: 560px) {
		.word-top {
			flex-direction: column;
		}

		.word-badges {
			justify-content: flex-start;
		}
	}
</style>
