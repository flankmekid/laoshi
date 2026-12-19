<script lang="ts">
	import { onMount } from 'svelte';
	import { page } from '$app/state';
	import { postJson } from '$lib/api';
	import { sync } from '$lib/offline/sync.svelte';
	import type { Token } from '$lib/types';
	import Icon from '$lib/components/Icon.svelte';
	import SpeakButton from '$lib/components/SpeakButton.svelte';
	import TokenText from '$lib/components/TokenText.svelte';

	interface Analysis {
		text: string;
		tokens: Token[];
		breakdown: {
			translation: string;
			pattern: string;
			parts: { text: string; role: string; note: string }[];
		} | null;
	}

	let text = $state(page.url.searchParams.get('text') ?? '');
	let result = $state.raw<Analysis | null>(null);
	let busy = $state<'words' | 'explain' | null>(null);
	let error = $state<string | null>(null);
	let kept = $state(false);

	async function analyze(explain: boolean) {
		const wanted = explain && result ? result.text : text.trim();
		if (!wanted || busy) return;
		busy = explain ? 'explain' : 'words';
		error = null;
		try {
			result = await postJson<Analysis>(`/api/analyze?explain=${explain}`, { text: wanted });
			if (!explain) kept = false;
		} catch (cause) {
			error = cause instanceof Error ? cause.message : 'That text could not be analysed.';
		} finally {
			busy = null;
		}
	}

	function keep() {
		if (!result) return;
		kept = true;
		void sync.record({
			notebook: {
				kind: 'sentence',
				title: result.text.slice(0, 200),
				body: result.breakdown?.translation ?? '',
				data: {}
			}
		});
	}

	onMount(() => void analyze(false));
</script>

<svelte:head>
	<title>Sentence · laoshi</title>
</svelte:head>

<main class="page">
	<a class="back-link" href="/learn"><Icon name="arrow-left" size={18} /> Learn</a>
	<h1 class="page-title">Take a sentence apart</h1>

	<form
		onsubmit={(event) => {
			event.preventDefault();
			void analyze(false);
		}}
	>
		<label class="label" for="sentence">Chinese text</label>
		<textarea id="sentence" class="textarea" lang="zh" maxlength="2000" bind:value={text}></textarea>
		<button class="btn btn-primary" type="submit" disabled={!text.trim() || busy !== null}>
			{busy === 'words' ? 'Splitting' : 'Split into words'}
		</button>
	</form>
	{#if error}<p class="error-box" role="alert">{error}</p>{/if}

	{#if result}
		<section>
			<div class="text">
				<TokenText tokens={result.tokens} source="reader" />
				<SpeakButton text={result.text} name="Hear it" />
			</div>
			<div class="row wrap">
				{#if !result.breakdown}
					<button
						class="btn btn-ghost btn-sm"
						type="button"
						disabled={busy !== null}
						onclick={() => analyze(true)}
					>
						{busy === 'explain' ? 'Explaining' : 'Explain the grammar'}
					</button>
				{/if}
				<button class="btn btn-quiet btn-sm" type="button" disabled={kept} onclick={keep}>
					{kept ? 'In your Notebook' : 'Save to Notebook'}
				</button>
			</div>
			{#if result.breakdown}
				<p>{result.breakdown.translation}</p>
				<ul>
					{#each result.breakdown.parts as part, index (index)}
						<li>
							<span lang="zh" class="cjk">{part.text}</span>
							<span><strong>{part.role}</strong> {part.note}</span>
						</li>
					{/each}
				</ul>
				{#if result.breakdown.pattern}<p class="notice">{result.breakdown.pattern}</p>{/if}
				<p class="muted small">Written by AI, so check anything that looks odd.</p>
			{/if}
		</section>
	{/if}
</main>

<style>
	.page,
	form,
	section {
		display: grid;
		gap: 14px;
	}

	.page {
		max-width: 720px;
	}

	.back-link,
	form .btn {
		justify-self: start;
	}

	.textarea {
		font-size: 1.25rem;
		min-height: 90px;
	}

	.text {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 14px;
		font-size: 1.5rem;
	}

	ul {
		margin: 0;
		padding: 0;
		list-style: none;
	}

	li {
		display: grid;
		grid-template-columns: minmax(70px, 120px) minmax(0, 1fr);
		align-items: baseline;
		gap: 14px;
		padding: 10px 0;
		border-top: 1px solid var(--line);
	}

	li .cjk {
		font-size: 1.3rem;
	}
</style>
