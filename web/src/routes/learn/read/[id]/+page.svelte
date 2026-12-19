<script lang="ts">
	import { pushState } from '$app/navigation';
	import { page } from '$app/state';
	import { audioPlayer } from '$lib/audio.svelte';
	import { sync } from '$lib/offline/sync.svelte';
	import { tokenOf } from '$lib/script';
	import type { Reading } from '$lib/types';
	import { wordPopup } from '$lib/wordpopup.svelte';
	import Icon from '$lib/components/Icon.svelte';
	import Lines from '$lib/components/Lines.svelte';

	let reading = $state.raw<Reading | null>(null);
	let error = $state<string | null>(null);
	let modern = $state(false);
	let translated = $state(false);
	let kept = $state(false);

	async function load(id: string) {
		error = null;
		try {
			reading = (await sync.read<Reading>(`/api/readings/${id}`)).data;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'This text could not be opened.';
		}
	}

	$effect(() => {
		void load(page.params.id!);
		return () => audioPlayer.stop();
	});

	function keep() {
		kept = true;
		void sync.record({
			notebook: {
				kind: 'reading',
				title: reading!.title,
				body: reading!.lines.map((line) => line.zh).join('\n'),
				data: { reading: reading!.id, author: reading!.author }
			}
		});
	}
</script>

<svelte:head>
	<title>{reading?.title ?? 'Reading'} · laoshi</title>
</svelte:head>

<main class="reading">
	<a class="back-link" href="/learn"><Icon name="arrow-left" size={18} /> Learn</a>
	{#if error}
		<div class="empty-state"><strong>This text could not be opened</strong><p>{error}</p></div>
	{:else if !reading}
		<div aria-busy="true"><span class="spinner"></span></div>
	{:else}
		<header>
			<h1 class="cjk-display" lang="zh">{reading.title}</h1>
			<p>{reading.title_en}</p>
			{#if reading.author}
				<p class="muted small"><span lang="zh">{reading.author}</span>, {reading.era}</p>
			{/if}
		</header>
		<div class="row wrap">
			<button
				class="btn btn-ghost btn-sm"
				type="button"
				aria-pressed={translated}
				onclick={() => (translated = !translated)}
				>{translated ? 'Hide English' : 'Show English'}</button
			>
			{#if reading.kind === 'poem'}
				<button
					class="btn btn-ghost btn-sm"
					type="button"
					aria-pressed={modern}
					onclick={() => (modern = !modern)}
					>{modern ? 'Hide modern Chinese' : 'Show modern Chinese'}</button
				>
			{/if}
			<button class="btn btn-quiet btn-sm" type="button" disabled={kept} onclick={keep}>
				{kept ? 'In your Notebook' : 'Save to Notebook'}
			</button>
		</div>
		<Lines lines={reading.lines} {translated} {modern} large />
		<p class="note">{reading.note}</p>

		{#if reading.literary.length}
			<section>
				<h2 class="section-title">Then and now</h2>
				<dl>
					{#each reading.literary as item (item.zh)}
						<div>
							<dt lang="zh" class="cjk">{item.zh}</dt>
							<dd><span lang="zh" class="cjk">{item.modern}</span> {item.en}</dd>
						</div>
					{/each}
				</dl>
			</section>
		{/if}
		<section>
			<h2 class="section-title">Words worth keeping</h2>
			<div class="row wrap">
				{#each reading.words as word (word.id)}
					<button
						class="btn btn-ghost"
						type="button"
						lang="zh"
						onclick={() => wordPopup.show(tokenOf(word), 'reader')}>{word.hanzi}</button
					>
				{/each}
			</div>
		</section>
		<section>
			<h2 class="section-title">Write from this text</h2>
			<div class="row wrap">
				{#each reading.characters as character (character)}
					<button type="button" class="character cjk-display" lang="zh"
						onclick={() => pushState('', { ...page.state, practiceText: character })}>{character}</button>
				{/each}
			</div>
		</section>
	{/if}
</main>

<style>
	.reading {
		display: grid;
		gap: 22px;
		width: min(680px, 100%);
		margin: 0 auto;
		padding: calc(12px + var(--safe-top)) var(--gutter) calc(40px + var(--safe-bottom));
	}

	.back-link {
		justify-self: start;
	}

	h1 {
		font-size: clamp(2.2rem, 8vw, 3.2rem);
	}

	.note {
		max-width: 60ch;
	}

	section {
		display: grid;
		gap: 12px;
		padding-top: 20px;
		border-top: 1px solid var(--line);
	}

	dl {
		display: grid;
		gap: 8px;
		margin: 0;
	}

	dl div {
		display: flex;
		align-items: baseline;
		gap: 18px;
	}

	dt {
		min-width: 3em;
		font-size: 1.25rem;
	}

	dd {
		margin: 0;
	}

	.character {
		display: grid;
		place-items: center;
		width: 72px;
		height: 72px;
		border: 1px solid var(--line-strong);
		border-radius: var(--radius-sm);
		background: var(--card-bright);
		font-size: 2.3rem;
		text-decoration: none;
	}
</style>
